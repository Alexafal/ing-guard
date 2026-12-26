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

from allium_scanner import OcrError, OcrResult, OcrUnavailableError, extract_text
from allium_scanner.menu import parse_menu_text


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


def test_huge_pixel_count_rejected(monkeypatch):
    from web import config as cfg

    monkeypatch.setattr(cfg, "MAX_IMAGE_PIXELS", 10)
    image_bytes = _make_image("hello", size=(10, 10))
    with pytest.raises(OcrError):
        extract_text(image_bytes, engine="tesseract")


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
