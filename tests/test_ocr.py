"""Tests for OCR and OCR-shaped menu parsing.

Tesseract-dependent tests are skipped when the binary is not installed.
pytest.mark.skipif is a decorator that skips a test when its condition is
true; here we check shutil.which("tesseract") so the suite stays green on
machines without Tesseract.
"""

import io
import shutil

import pytest
from PIL import Image, ImageDraw, ImageFont

from allium_scanner import (
    OcrBusyError,
    OcrError,
    OcrResult,
    OcrUnavailableError,
    extract_text,
)
from allium_scanner.menu import parse_menu_text
from allium_scanner.ocr import _downscale_image, _extract_gemini


def _make_image(text: str, size=(400, 200)) -> bytes:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    draw.text((10, 10), text, fill="black", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


TESSERACT_AVAILABLE = shutil.which("tesseract") is not None


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="tesseract binary not installed")
def test_ocr_reads_simple_text():
    image_bytes = _make_image("Pesto Pasta\ngarlic bread")
    result = extract_text(image_bytes)
    assert isinstance(result, OcrResult)
    assert "pesto" in result.text.lower() or "pasta" in result.text.lower()
    assert "garlic" in result.text.lower() or "bread" in result.text.lower()
    assert result.source == "ocr"
    assert result.mean_confidence >= 0


def test_non_image_bytes_raise_clear_error():
    with pytest.raises(OcrError):
        extract_text(b"this is not an image")
    # OcrError subclasses ValueError, so either works.
    with pytest.raises(ValueError):
        extract_text(b"this is not an image")


def test_downscale_image_reduces_large_photo():
    image_bytes = _make_image("hello", size=(4000, 1000))
    small = _downscale_image(
        image_bytes, max_side=1000, max_pixels=25_000_000,
    )
    assert len(small) < len(image_bytes)
    with Image.open(io.BytesIO(small)) as result:
        assert result.format == "JPEG"
        assert max(result.size) <= 1000
        assert result.size[0] > result.size[1]


def test_downscale_image_respects_pixel_limit():
    image_bytes = _make_image("hello", size=(400, 400))
    small = _downscale_image(
        image_bytes, max_side=5000, max_pixels=10_000,
    )
    with Image.open(io.BytesIO(small)) as result:
        assert result.size[0] * result.size[1] <= 10_000


def test_downscale_image_keeps_small_photo_unchanged():
    image_bytes = _make_image("hello", size=(100, 100))
    result = _downscale_image(
        image_bytes, max_side=1000, max_pixels=25_000_000,
    )
    assert result is image_bytes


def _fake_gemini_http(monkeypatch, status_code=200, text="", reply="Dish A"):
    import httpx
    from web import config as cfg

    monkeypatch.setattr(cfg, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(cfg, "MAX_IMAGE_PIXELS", 25_000_000)
    monkeypatch.setattr(cfg, "GEMINI_MAX_IMAGE_SIDE", 2048)
    captured = {}

    class FakeResponse:
        def __init__(self):
            self.status_code = status_code
            self.text = text

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": reply}]}}
                ]
            }

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, json=None):
            captured["payload"] = json
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    return captured


def test_gemini_downscales_photo_before_upload(monkeypatch):
    import base64

    captured = _fake_gemini_http(monkeypatch, status_code=200)
    image_bytes = _make_image("menu", size=(3000, 1500))
    result = _extract_gemini(image_bytes)
    assert result.text == "Dish A"
    encoded = captured["payload"]["contents"][0]["parts"][1]["inline_data"]["data"]
    sent = base64.b64decode(encoded)
    with Image.open(io.BytesIO(sent)) as image:
        assert image.format == "JPEG"
        assert max(image.size) <= 2048


@pytest.mark.parametrize(
    "status,text",
    [
        (429, ""),
        (503, ""),
        (500, "The model is overloaded. Try again later."),
    ],
)
def test_gemini_busy_raises_retry_error(monkeypatch, status, text):
    _fake_gemini_http(monkeypatch, status_code=status, text=text)
    with pytest.raises(OcrBusyError) as info:
        _extract_gemini(_make_image("menu"))
    assert "try again" in str(info.value).lower()


def test_gemini_payload_too_large_gives_clear_error(monkeypatch):
    _fake_gemini_http(
        monkeypatch, status_code=413,
        text="Request payload size exceeds the limit",
    )
    with pytest.raises(OcrError) as info:
        _extract_gemini(_make_image("menu"))
    assert not isinstance(info.value, OcrBusyError)
    assert "too large" in str(info.value).lower()


def test_extract_text_downscales_large_local_photo(monkeypatch):
    from allium_scanner import ocr as ocr_module
    from web import config as cfg

    seen = {}

    def fake_rapidocr(image_bytes, columns=None):
        with Image.open(io.BytesIO(image_bytes)) as image:
            seen["size"] = image.size
        return OcrResult(
            text="Dish A", mean_confidence=90.0, low_confidence_ratio=0.0,
        )

    monkeypatch.setattr(cfg, "MAX_IMAGE_PIXELS", 25_000_000)
    monkeypatch.setattr(cfg, "MAX_IMAGE_SIDE", 1200)
    monkeypatch.setattr(ocr_module, "_extract_rapidocr", fake_rapidocr)
    image_bytes = _make_image("menu", size=(3000, 1500))
    result = extract_text(image_bytes, engine="rapidocr", columns=1)
    assert result.text == "Dish A"
    assert max(seen["size"]) <= 1200


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="tesseract binary not installed")
def test_blank_image_gives_warning_not_crash():
    image = Image.new("RGB", (200, 100), "white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    result = extract_text(buffer.getvalue())
    assert result.warnings, "expected a warning for a blank image"
    # No crash; text may be empty.
    assert isinstance(result.text, str)


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="tesseract binary not installed")
def test_rotated_exif_image_handled():
    image = Image.new("RGB", (300, 120), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    draw.text((10, 10), "Bawang Goreng", fill="black", font=font)
    exif = Image.Exif()
    exif[274] = 6  # rotated 90 degrees via metadata
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", exif=exif)
    result = extract_text(buffer.getvalue())
    # Either the transposed text is readable or at least no crash.
    assert isinstance(result.text, str)
    assert result.warnings is not None


def test_ocr_unavailable_error_is_value_error():
    # Sanity: the class hierarchy allows catching as ValueError/RuntimeError.
    assert issubclass(OcrUnavailableError, ValueError)
    assert issubclass(OcrUnavailableError, RuntimeError)


# Parser tests with strings shaped like OCR output.
def test_parse_ocr_messy_spacing():
    text = "Pesto  Pasta  -  basil,  pine nuts , parmesan   Rp 25.000\n\nBAWANG GORENG: fried shallots 25k"
    items = parse_menu_text(text)
    assert len(items) == 2
    assert items[0].name == "Pesto Pasta"
    assert items[1].name == "BAWANG GORENG"


def test_parse_ocr_prices_and_headings():
    text = "STEAMED RICE\nplain white rice\n$12.50\n\nTomato Soup\ntomato, cream\n"
    items = parse_menu_text(text)
    assert len(items) == 2
    assert items[0].name == "STEAMED RICE"
    assert items[1].description == "tomato, cream"
