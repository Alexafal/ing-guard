import io
import shutil

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from web.main import app

client = TestClient(app)

TESSERACT_AVAILABLE = shutil.which("tesseract") is not None


def _make_image(text: str = "Garlic Bread", size=(400, 120)) -> bytes:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    draw.text((10, 10), text, fill="black", font=font)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_oversized_upload_returns_413():
    too_big = b"x" * (9 * 1024 * 1024)
    response = client.post(
        "/upload",
        files={"file": ("big.jpg", too_big, "image/jpeg")},
    )
    assert response.status_code == 413


def test_text_file_renamed_jpg_returns_400():
    response = client.post(
        "/upload",
        files={"file": ("menu.jpg", b"this is not an image", "image/jpeg")},
    )
    assert response.status_code == 400


@pytest.mark.skipif(not TESSERACT_AVAILABLE, reason="tesseract binary not installed")
def test_valid_image_shows_review_page_with_text():
    image_bytes = _make_image("Garlic Bread")
    response = client.post(
        "/upload",
        files={"file": ("menu.png", image_bytes, "image/png")},
    )
    assert response.status_code == 200
    assert "Review the text we read" in response.text
    assert "garlic" in response.text.lower()


def test_gemini_busy_returns_503_with_retry_message(monkeypatch):
    from allium_scanner.ocr import GEMINI_BUSY_MESSAGE, OcrBusyError

    def _busy(*args, **kwargs):
        raise OcrBusyError(GEMINI_BUSY_MESSAGE)

    monkeypatch.setattr("allium_scanner.ocr.extract_text", _busy)
    image_bytes = _make_image("Garlic Bread")
    response = client.post(
        "/upload",
        files={"file": ("menu.png", image_bytes, "image/png")},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == GEMINI_BUSY_MESSAGE
    assert "try again" in response.json()["detail"].lower()


def test_tesseract_missing_returns_503(monkeypatch):
    from allium_scanner.ocr import OcrUnavailableError

    def _missing():
        raise OcrUnavailableError("Tesseract is not installed.")

    monkeypatch.setattr("allium_scanner.ocr._ensure_tesseract", _missing)
    image_bytes = _make_image("Garlic Bread")
    response = client.post(
        "/upload",
        files={"file": ("menu.png", image_bytes, "image/png")},
    )
    assert response.status_code == 503
    assert "OCR is not available" in response.text


def test_final_results_show_ocr_banner():
    response = client.post("/", data={"menu_text": "Garlic Bread", "ocr": "1"})
    assert response.status_code == 200
    assert (
        "Text was read from a photo. Compare it with the menu before trusting any result."
        in response.text
    )
    assert "garlic" in response.text.lower()
