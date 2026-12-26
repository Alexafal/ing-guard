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
    column_texts: List[str] = field(default_factory=list)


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


def _extract_rapidocr(image_bytes: bytes, columns=None) -> OcrResult:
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
        column_texts=[text] if text.strip() else [],
    )


def _extract_gemini(image_bytes: bytes, columns=None) -> OcrResult:
    """Use Google Gemini vision to read a menu photo."""
    import base64

    api_key = _setting("GEMINI_API_KEY", None)
    if not api_key:
        raise OcrUnavailableError(
            "Gemini API key is not set. Add GEMINI_API_KEY to .env."
        )
    model = _setting("GEMINI_MODEL", "gemini-3.5-flash")

    # Downscale very large photos so they fit API limits and memory.
    max_pixels = _setting("MAX_IMAGE_PIXELS", 25_000_000)
    try:
        with Image.open(io.BytesIO(image_bytes)) as probe:
            width, height = probe.size
            if width * height > max_pixels:
                scale = (max_pixels / (width * height)) ** 0.5
                new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
                resized = probe.convert("RGB").resize(new_size, Image.LANCZOS)
                buffer = io.BytesIO()
                resized.save(buffer, format="JPEG", quality=90)
                image_bytes = buffer.getvalue()
    except Exception:
        pass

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
        column_texts=[text] if text.strip() else [],
    )



# Named thresholds for word-level grouping.
LINE_Y_TOLERANCE_FACTOR = 0.5
BLOCK_GAP_FACTOR = 1.5
MIN_LINE_TOLERANCE_PX = 5


def split_columns(image, columns=None, gap_ratio=None):
    """Split an image into vertical strips (columns).

    With ``columns`` set, split into that many equal strips. Otherwise
    auto-detect columns from a vertical projection profile: count dark
    pixels per x-column, find wide low (near-empty) gaps, and cut at
    their midpoints. Returns ``[image]`` when no clear gaps are found.

    Uses numpy (BSD license) for the projection sum; numpy is already a
    dependency of the optional RapidOCR backend.
    """
    if not isinstance(image, Image.Image):
        raise OcrError("split_columns expects a PIL Image.")

    if gap_ratio is None:
        gap_ratio = _setting("COLUMN_GAP_RATIO", 0.02)
    try:
        gap_ratio = float(gap_ratio)
    except (TypeError, ValueError):
        gap_ratio = 0.02

    width, height = image.size

    if columns is not None:
        try:
            columns = int(columns)
        except (TypeError, ValueError):
            columns = None
        if columns and columns > 1:
            strips = []
            strip_width = width // columns
            for index in range(columns):
                left = index * strip_width
                right = width if index == columns - 1 else (index + 1) * strip_width
                strips.append(image.crop((left, 0, right, height)))
            return strips
        return [image.copy()]

    try:
        import numpy as np
    except ImportError as error:
        raise OcrError("numpy is required for column splitting.") from error

    gray = image.convert("L")
    array = np.asarray(gray)
    # Dark pixels are those below a mid-tone threshold.
    dark = array < 128
    profile = dark.sum(axis=0)

    median_profile = float(np.median(profile)) if profile.size else 0.0
    max_profile = float(profile.max()) if profile.size else 0.0
    if max_profile <= 0:
        return [image.copy()]

    if median_profile < 5:
        threshold = max(2.0, max_profile * 0.05)
    else:
        threshold = median_profile * 0.7
    empty = profile <= threshold

    runs = []
    start = None
    for x, is_empty in enumerate(empty):
        if is_empty and start is None:
            start = x
        if (not is_empty or x == width - 1) and start is not None:
            end = x if is_empty else x - 1
            runs.append((start, end))
            start = None

    margin = max(1, int(width * 0.05))
    min_gap = max(2, int(width * gap_ratio))

    candidate_gaps = []
    for start, end in runs:
        gap_width = end - start + 1
        if gap_width < min_gap:
            continue
        if start < margin or end > width - margin:
            continue
        candidate_gaps.append((start, end, gap_width))

    if not candidate_gaps:
        return [image.copy()]

    max_gap = max(gap[2] for gap in candidate_gaps)
    # Keep only gaps that are at least half as wide as the widest gap.
    # This avoids splitting on small gutters inside a single column.
    selected_gaps = [gap for gap in candidate_gaps if gap[2] >= max_gap * 0.5]

    cuts = sorted({(start + end) // 2 for start, end, _ in selected_gaps})

    cuts = sorted(set(cuts))
    if not cuts:
        return [image.copy()]

    boundaries = [0] + cuts + [width]
    strips = []
    for left, right in zip(boundaries, boundaries[1:]):
        if right - left < 2:
            continue
        strips.append(image.crop((left, 0, right, height)))
    return strips if strips else [image.copy()]


def group_words_into_lines(data):
    """Group Tesseract image_to_data output into dish blocks.

    Returns a list of blocks. Each block is a list of text lines.
    Line 1 is the dish name and the rest is the description.
    """
    try:
        import pandas as pd
    except ImportError as error:
        raise OcrError("pandas is required for word grouping.") from error

    if isinstance(data, dict):
        frame = pd.DataFrame(data)
    elif isinstance(data, pd.DataFrame):
        frame = data.copy()
    else:
        raise OcrError("group_words_into_lines expects a dict or DataFrame.")

    required = {"left", "top", "width", "height", "conf", "text"}
    if not required.issubset(set(frame.columns)):
        raise OcrError(
            "image_to_data output must include columns: "
            "left, top, width, height, conf, text."
        )

    # Drop empty text and rows with conf < 0.
    frame = frame.copy()
    frame["text"] = frame["text"].astype(str)
    frame = frame[frame["text"].str.strip() != ""]
    frame["conf"] = pd.to_numeric(frame["conf"], errors="coerce")
    frame = frame[frame["conf"].fillna(0) >= 0]
    for column in ("left", "top", "width", "height"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0).astype(int)

    if frame.empty:
        return []

    frame = frame.sort_values(["top", "left"])

    median_height = float(frame["height"].median()) if not frame.empty else 0.0
    tolerance = max(MIN_LINE_TOLERANCE_PX, int(median_height * LINE_Y_TOLERANCE_FACTOR))

    # Group words into lines by y-proximity.
    line_entries = []  # list of (top, [words with left])
    current_top = None
    current_words = []
    for _, row in frame.iterrows():
        top = int(row["top"])
        left = int(row["left"])
        word = str(row["text"]).strip()
        if current_top is None or top - current_top > tolerance:
            if current_words:
                current_words.sort(key=lambda item: item[0])
                line_entries.append(
                    (current_top, [item[1] for item in current_words])
                )
            current_top = top
            current_words = [(left, word)]
        else:
            current_words.append((left, word))
    if current_words:
        current_words.sort(key=lambda item: item[0])
        line_entries.append((current_top, [item[1] for item in current_words]))

    if not line_entries:
        return []

    lines = [(top, " ".join(words)) for top, words in line_entries]

    spacings = [lines[i + 1][0] - lines[i][0] for i in range(len(lines) - 1)]
    if spacings:
        median_spacing = float(sorted(spacings)[len(spacings) // 2])
    else:
        median_spacing = 0.0
    gap_threshold = median_spacing * BLOCK_GAP_FACTOR if median_spacing > 0 else float("inf")

    blocks = [[lines[0][1]]]
    for index in range(1, len(lines)):
        gap = lines[index][0] - lines[index - 1][0]
        if gap > gap_threshold:
            blocks.append([lines[index][1]])
        else:
            blocks[-1].append(lines[index][1])

    return blocks


def group_lines_into_blocks(lines):
    """Group a flat list of text lines into dish blocks.

    Blank lines separate blocks. Without blank lines, all lines form one
    block, because there is no position data to measure gaps.
    """
    if not lines:
        return []
    blocks = []
    current = []
    for line in lines:
        if str(line).strip() == "":
            if current:
                blocks.append(current)
                current = []
        else:
            current.append(str(line).strip())
    if current:
        blocks.append(current)
    return blocks if blocks else [[]]


def group_words_into_blocks(data):
    """Convenience alias: words -> blocks."""
    return group_words_into_lines(data)

def installed_tesseract_languages() -> list[str]:
    """Return the language packs Tesseract has installed.

    Runs ``tesseract --list-langs`` and parses its output. Returns an empty
    list when Tesseract is missing or the call fails.
    """
    import subprocess

    cmd = None
    try:
        cmd = _ensure_tesseract()
    except Exception:
        return []
    try:
        completed = subprocess.run(
            [cmd, "--list-langs"],
            capture_output=True, text=True, timeout=10,
        )
    except Exception:
        return []
    output = (completed.stdout or "") + "\n" + (completed.stderr or "")
    langs = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.lower().startswith("list of available"):
            continue
        if line not in langs:
            langs.append(line)
    return langs


def _validate_tesseract_langs(langs: str) -> None:
    """Raise OcrUnavailableError if a requested pack is not installed."""
    installed = set(installed_tesseract_languages())
    if not installed:
        # Cannot validate without Tesseract; let the real call fail later.
        return
    for code in langs.split("+"):
        code = code.strip()
        if not code:
            continue
        if code not in installed:
            raise OcrUnavailableError(
                f"Tesseract language pack '{code}' is not installed. "
                f"Installed packs: {', '.join(sorted(installed))}. "
                "Install more with: brew install tesseract-lang (macOS) or "
                "apt install tesseract-ocr-<lang> (Ubuntu)."
            )


def extract_text(image_bytes: bytes, engine: str | None = None, columns=None, langs=None) -> OcrResult:
    """Turn image bytes into text using Tesseract.

    The image is decoded in memory only. It is never written to disk and
    the extracted text is never logged.
    """
    if not isinstance(image_bytes, (bytes, bytearray)):
        raise OcrError(
            "Image data must be bytes; got "
            f"{type(image_bytes).__name__}."
        )

    if langs is None:
        langs = _setting("OCR_LANGS", "eng+ind")
    langs = str(langs).strip() or _setting("OCR_LANGS", "eng+ind")
    timeout = _setting("OCR_TIMEOUT_SECONDS", 30)
    max_pixels = _setting("MAX_IMAGE_PIXELS", 25_000_000)

    if engine is None:
        engine = _setting("OCR_ENGINE", "tesseract")
    engine_name = str(engine).lower()

    # Validate Tesseract language packs up front for the tesseract engine.
    if engine_name == "tesseract":
        _validate_tesseract_langs(langs)

    # Enforce our own pixel limit up front to avoid decompression bombs.
    # Pillow also has a guard, but we want a clear error message. Gemini
    # downscales large images instead of failing.
    try:
        probe = Image.open(io.BytesIO(image_bytes))
        width, height = probe.size
        probe.close()
    except Exception as error:
        raise OcrError(f"Could not read image: {error}") from error

    if width * height > max_pixels and engine_name != "gemini":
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

    if engine_name in ("rapidocr", "gemini"):
        # Honor column splitting for these backends too: split the image
        # into strips and OCR each one, then merge the results.
        strips = None
        try:
            with Image.open(io.BytesIO(image_bytes)) as raw:
                image = ImageOps.exif_transpose(raw)
                strips = split_columns(image, columns=columns)
        except Exception:
            strips = None
        if not strips or len(strips) <= 1:
            if engine_name == "rapidocr":
                return _extract_rapidocr(image_bytes, columns=None)
            return _extract_gemini(image_bytes, columns=None)

        extract_fn = (
            _extract_rapidocr if engine_name == "rapidocr"
            else _extract_gemini
        )
        texts = []
        confidences = []
        low_ratios = []
        warnings = []
        column_texts = []
        mean_confs = []
        for strip in strips:
            buffer = io.BytesIO()
            strip.convert("RGB").save(buffer, format="PNG")
            strip_bytes = buffer.getvalue()
            result = extract_fn(strip_bytes, columns=None)
            if result.text.strip():
                texts.append(result.text.strip())
                column_texts.append(result.text.strip())
            if result.mean_confidence:
                mean_confs.append(result.mean_confidence)
            low_ratios.append(result.low_confidence_ratio)
            warnings.extend(result.warnings)
        merged_text = "\n\n".join(texts)
        merged_conf = (
            sum(mean_confs) / len(mean_confs) if mean_confs else 0.0
        )
        merged_low = (
            sum(low_ratios) / len(low_ratios) if low_ratios else 0.0
        )
        # De-duplicate warnings while keeping order.
        seen = set()
        unique_warnings = []
        for warning in warnings:
            if warning not in seen:
                seen.add(warning)
                unique_warnings.append(warning)
        return OcrResult(
            text=merged_text,
            mean_confidence=merged_conf,
            low_confidence_ratio=merged_low,
            warnings=unique_warnings,
            source="ocr",
            column_texts=column_texts,
        )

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

    ocr_psm = int(_setting("OCR_PSM", 4))
    strips = split_columns(image, columns=columns)

    strip_texts = []
    confidences = []

    for strip in strips:
        # Run OCR with per-word confidence. image_to_string gives no confidence,
        # so we use image_to_data instead.
        try:
            data = pytesseract.image_to_data(
                strip,
                lang=langs,
                timeout=timeout,
                output_type=pytesseract.Output.DICT,
                config=f"--psm {ocr_psm}",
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

        # Collect per-word confidence, dropping very low-confidence words.
        strip_confidences = []
        for index, word in enumerate(data.get("text", [])):
            if not word or not str(word).strip():
                continue
            conf_raw = data["conf"][index]
            try:
                conf_check = float(conf_raw)
            except (TypeError, ValueError):
                conf_check = 0.0
            if conf_check < 30:
                continue
            conf = conf_check if conf_check >= 0 else 0.0
            strip_confidences.append(conf)
        confidences.extend(strip_confidences)

        # Group words into lines and dish blocks.
        blocks = group_words_into_lines(data)
        block_texts = ["\n".join(block) for block in blocks if block]
        strip_text = "\n\n".join(block_texts)
        strip_texts.append(strip_text)

    text = "\n\n".join(part for part in strip_texts if part.strip())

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
        column_texts=strip_texts,
    )
