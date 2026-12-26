"""Compare Tesseract page segmentation modes (PSM) on a single image.

Usage:
    python scripts/ocr_psm_compare.py path/to/menu.jpg

This is a diagnostic helper only. It does not change production code and
does not write the image or the OCR text to disk.

PSM meanings (Tesseract):
    3  = fully automatic page segmentation (default). Good general choice.
    4  = assume a single column of text of variable sizes. Good for
         single-column menus and for each strip after column splitting.
    6  = assume a single uniform block of text. Good for small, dense
         blocks with no columns.
    11 = sparse text, find as much text as possible. Good for menus with
         lots of whitespace or irregular placement.
    12 = sparse text with OSD. Good when orientation or script detection
         is needed; slower.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from PIL import Image, ImageOps


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python scripts/ocr_psm_compare.py <image-path>", file=sys.stderr)
        return 2

    image_path = Path(sys.argv[1])
    if not image_path.is_file():
        print(f"Image not found: {image_path}", file=sys.stderr)
        return 2

    try:
        import pytesseract
    except ImportError:
        print("pytesseract is not installed. Run: pip install pytesseract Pillow", file=sys.stderr)
        return 2

    cmd = "tesseract"
    # Respect TESSERACT_CMD if set.
    import os
    import shutil

    tesseract_cmd = os.environ.get("TESSERACT_CMD") or cmd
    if not (Path(tesseract_cmd).is_file() or shutil.which(tesseract_cmd)):
        print(
            "Tesseract is not installed or not on PATH. "
            "See the README for install steps.",
            file=sys.stderr,
        )
        return 2

    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    langs = os.environ.get("OCR_LANGS", "eng+ind")

    try:
        with Image.open(image_path) as raw:
            image = ImageOps.exif_transpose(raw)
            image = image.convert("L")
            image = ImageOps.autocontrast(image)
            image.load()
    except Exception as error:
        print(f"Could not read image: {error}", file=sys.stderr)
        return 2

    psms = (3, 4, 6, 11, 12)
    total_start = time.perf_counter()

    for psm in psms:
        start = time.perf_counter()
        try:
            text = pytesseract.image_to_string(
                image,
                lang=langs,
                config=f"--psm {psm}",
            )
        except Exception as error:
            elapsed = time.perf_counter() - start
            print(f"\n===== PSM {psm} (failed in {elapsed:.2f}s) =====")
            print(f"Error: {error}")
            continue
        elapsed = time.perf_counter() - start
        print(f"\n===== PSM {psm} ({elapsed:.2f}s) =====")
        print(text.rstrip("\n"))

    total_elapsed = time.perf_counter() - total_start
    print(f"\nTotal time: {total_elapsed:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
