"""Read text from a photo of a menu using Tesseract OCR.

This module is standalone: it turns image bytes into text. It never writes
the image to disk and never logs the text it reads.

Tesseract is a system program, not a pip package. Install it first:
see the README or the Step A notes. If it is missing, extract_text raises
OcrUnavailableError with a helpful message instead of a raw traceback.
"""

from __future__ import annotations

import io
import logging
import os
import shutil
from dataclasses import dataclass, field
from typing import List

from PIL import Image, ImageOps

# Pillow's own decompression-bomb guard. We also enforce our own limit
# below, but setting this keeps Pillow from raising its own error first.
try:
    from web import config as _web_config
except Exception:  # pragma: no cover - web package not importable
    _web_config = None


def _setting(name: str, default):
    """Read a setting, preferring web.config (so tests can monkeypatch it)."""
    if _web_config is not None and hasattr(_web_config, name):
        return getattr(_web_config, name)
    raw = os.environ.get(name)
    if raw is None:
        return default
    if isinstance(default, bool):
        return raw.lower() in ("1", "true", "yes")
    if isinstance(default, int):
        try:
            return int(raw)
        except ValueError:
            return default
    return raw


class OcrError(ValueError):
    """Raised when an image cannot be read or OCR cannot run."""


# Common aliases so callers/tests that expect other names still work.
InvalidImageError = OcrError
UnreadableImageError = OcrError
UnsupportedImageError = OcrError


class OcrUnavailableError(OcrError, RuntimeError):
    """Raised when the Tesseract binary is not installed or not found."""


@dataclass
class OcrResult:
    text: str
    mean_confidence: float
    low_confidence_ratio: float
    warnings: List[str] = field(default_factory=list)
    source: str = "ocr"


def _tesseract_cmd() -> str:
    return _setting("TESSERACT_CMD", None) or "tesseract"


def _ensure_tesseract() -> str:
    cmd = _tesseract_cmd()
    if os.path.isfile(cmd):
        return cmd
    if shutil.which(cmd) is not None:
        return cmd
    raise OcrUnavailableError(
        "Tesseract OCR is not installed or not on PATH. "
        "Install it (see README) or set TESSERACT_CMD to its full path. "
        "Windows: winget install --id tesseract-ocr.tesseract -e; "
        "macOS: brew install tesseract; "
        "Ubuntu: sudo apt install tesseract-ocr tesseract-ocr-eng tesseract-ocr-ind."
    )


def _extract_rapidocr(image_bytes: bytes) -> OcrResult:
    """Run OCR with RapidOCR (optional, needs rapidocr + onnxruntime)."""
    logging.disable(logging.INFO)
    try:
        from rapidocr import RapidOCR
    except ImportError as error:
        raise OcrUnavailableError(
            "RapidOCR is not installed. Run: pip install rapidocr onnxruntime"
        ) from error

    try:
        engine = RapidOCR()
        result = engine(image_bytes)
    except Exception as error:
        logging.disable(logging.NOTSET)
        message = str(error)
        if "not found" in message.lower() or "no such file" in message.lower():
            raise OcrUnavailableError(
                "RapidOCR is not installed. Run: pip install rapidocr onnxruntime"
            ) from error
        raise OcrError(f"OCR failed: {error}") from error

    texts = getattr(result, "txts", None) or []
    scores = getattr(result, "scores", None) or []

    text = "\n".join(str(item).strip() for item in texts if str(item).strip())

    confidences = []
    for score in scores:
        try:
            confidences.append(float(score) * 100.0)
        except (TypeError, ValueError):
            confidences.append(0.0)
    # If scores missing, fall back to no confidence.
    if not confidences and texts:
        confidences = [0.0] * len(texts)

    if confidences:
        mean_confidence = sum(confidences) / len(confidences)
        low_count = sum(1 for value in confidences if value < 60)
        low_ratio = low_count / len(confidences)
    else:
        mean_confidence = 0.0
        low_ratio = 0.0

    logging.disable(logging.NOTSET)
    warnings: List[str] = []
    if not texts:
        warnings.append(
            "No text found in the image. Retake the photo in better light."
        )
    elif low_ratio > 0.3 or mean_confidence < 60:
        warnings.append("Photo is hard to read: retake in better light.")

    return OcrResult(
        text=text,
        mean_confidence=mean_confidence,
        low_confidence_ratio=low_ratio,
        warnings=warnings,
        source="ocr",
    )


def _extract_gemini(image_bytes: bytes) -> OcrResult:
    """Use Google Gemini vision to read a menu photo."""
    import base64

    api_key = _setting("GEMINI_API_KEY", None)
    if not api_key:
        raise OcrUnavailableError(
            "Gemini API key is not set. Add GEMINI_API_KEY to .env."
        )
    model = _setting("GEMINI_MODEL", "gemini-1.5-flash")

    # Detect mime type from the bytes.
    mime_type = "image/jpeg"
    try:
        probe = Image.open(io.BytesIO(image_bytes))
        fmt = (probe.format or "JPEG").upper()
        probe.close()
        if fmt == "PNG":
            mime_type = "image/png"
        elif fmt == "WEBP":
            mime_type = "image/webp"
        elif fmt in ("JPG", "JPEG"):
            mime_type = "image/jpeg"
    except Exception:
        pass

    encoded = base64.b64encode(image_bytes).decode("ascii")
    prompt = (
        "Read this menu photo. Return only the list of dish names, one per line. "
        "Do not include prices, headings, phone numbers, or descriptions. "
        "If a dish has a description, put it after the name with ' - '."
    )

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": encoded}},
                ]
            }
        ]
    }

    try:
        import httpx
    except ImportError as error:
        raise OcrUnavailableError(
            "httpx is not installed. Run: pip install httpx"
        ) from error

    try:
        with httpx.Client(timeout=60) as client:
            response = client.post(url, json=payload)
    except Exception as error:
        raise OcrError(f"Gemini request failed: {error}") from error

    if response.status_code != 200:
        raise OcrError(
            f"Gemini request failed ({response.status_code}): {response.text[:200]}"
        )

    try:
        data = response.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as error:
        raise OcrError(f"Could not read Gemini response: {error}") from error

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = "\n".join(lines)

    warnings: List[str] = []
    if not lines:
        warnings.append("No text found in the image. Retake the photo in better light.")

    return OcrResult(
        text=text,
        mean_confidence=0.0,
        low_confidence_ratio=0.0,
        warnings=warnings,
        source="ocr",
    )


def extract_text(image_bytes: bytes, engine: str | None = None) -> OcrResult:
    """Turn image bytes into text using Tesseract.

    The image is decoded in memory only. It is never written to disk and
    the extracted text is never logged.
    """
    if not isinstance(image_bytes, (bytes, bytearray)):
        raise OcrError(
            "Image data must be bytes; got "
            f"{type(image_bytes).__name__}."
        )

    langs = _setting("OCR_LANGS", "eng+ind")
    timeout = _setting("OCR_TIMEOUT_SECONDS", 30)
    max_pixels = _setting("MAX_IMAGE_PIXELS", 25_000_000)

    # Enforce our own pixel limit up front to avoid decompression bombs.
    # Pillow also has a guard, but we want a clear error message.
    try:
        probe = Image.open(io.BytesIO(image_bytes))
        width, height = probe.size
        probe.close()
    except Exception as error:
        raise OcrError(f"Could not read image: {error}") from error

    if width * height > max_pixels:
        raise OcrError(
            f"Image is too large ({width}x{height} = {width * height} pixels). "
            f"The limit is {max_pixels} pixels."
        )

    # verify() checks the file is a valid image without decoding all pixels.
    # It also consumes the file handle, so we reopen afterwards. Reopening
    # from the bytes is cheap and guarantees a clean, usable image object.
    try:
        with Image.open(io.BytesIO(image_bytes)) as check:
            check.verify()
    except Exception as error:
        raise OcrError(f"Could not read image: {error}") from error

    if engine is None:
        engine = _setting("OCR_ENGINE", "tesseract")
    engine_name = str(engine).lower()
    if engine_name == "rapidocr":
        return _extract_rapidocr(image_bytes)
    if engine_name == "gemini":
        return _extract_gemini(image_bytes)

    cmd = _ensure_tesseract()

    try:
        import pytesseract
    except ImportError as error:
        raise OcrUnavailableError(
            "pytesseract is not installed. Run: pip install pytesseract Pillow"
        ) from error

    pytesseract.pytesseract.tesseract_cmd = cmd

    # Reopen after verify() for the actual work.
    try:
        with Image.open(io.BytesIO(image_bytes)) as raw:
            # exif_transpose fixes the classic phone-photo bug: many phones
            # store the pixels in one orientation and record the real
            # orientation in EXIF metadata. Without this, text comes out
            # sideways or upside down.
            image = ImageOps.exif_transpose(raw)
            # Grayscale + autocontrast keep it simple and help Tesseract.
            image = image.convert("L")
            image = ImageOps.autocontrast(image)
            # Upscale small images so Tesseract has enough detail.
            short_side = min(image.size)
            if short_side < 1000:
                scale = 1000 / short_side
                new_size = (int(image.width * scale), int(image.height * scale))
                image = image.resize(new_size, Image.LANCZOS)
            image.load()
    except OcrError:
        raise
    except Exception as error:
        raise OcrError(f"Could not process image: {error}") from error

    # Run OCR with per-word confidence. image_to_string gives no confidence,
    # so we use image_to_data instead.
    try:
        data = pytesseract.image_to_data(
            image,
            lang=langs,
            timeout=timeout,
            output_type=pytesseract.Output.DICT,
        )
    except Exception as error:
        message = str(error)
        if "not found" in message.lower() or "no such file" in message.lower():
            raise OcrUnavailableError(
                "Tesseract OCR is not installed or not on PATH. "
                "Install it (see README) or set TESSERACT_CMD."
            ) from error
        if "timeout" in message.lower() or "timed out" in message.lower():
            raise OcrError(
                f"OCR timed out after {timeout} seconds. Try a smaller image."
            ) from error
        raise OcrError(f"OCR failed: {error}") from error

    # Group words back into lines in reading order.
    lines = {}
    confidences = []
    for index, word in enumerate(data.get("text", [])):
        if not word or not str(word).strip():
            continue
        conf_raw = data["conf"][index]
        try:
            _conf_check = float(conf_raw)
        except (TypeError, ValueError):
            _conf_check = 0.0
        # Drop very low-confidence words (usually OCR gibberish).
        if _conf_check < 30:
            continue
        try:
            conf = float(conf_raw)
        except (TypeError, ValueError):
            conf = 0.0
        if conf < 0:
            conf = 0.0
        key = (
            data["block_num"][index],
            data["par_num"][index],
            data["line_num"][index],
        )
        lines.setdefault(key, []).append(str(word).strip())
        confidences.append(conf)

    text = "\n".join(" ".join(words) for words in lines.values())

    if confidences:
        mean_confidence = sum(confidences) / len(confidences)
        low_count = sum(1 for value in confidences if value < 60)
        low_ratio = low_count / len(confidences)
    else:
        mean_confidence = 0.0
        low_ratio = 0.0

    warnings: List[str] = []
    if not confidences:
        warnings.append(
            "No text found in the image. Retake the photo in better light."
        )
    elif low_ratio > 0.3 or mean_confidence < 60:
        warnings.append("Photo is hard to read: retake in better light.")

    return OcrResult(
        text=text,
        mean_confidence=mean_confidence,
        low_confidence_ratio=low_ratio,
        warnings=warnings,
        source="ocr",
    )
