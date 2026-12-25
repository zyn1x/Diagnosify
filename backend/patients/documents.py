import io
import re
from datetime import date
from pathlib import Path

import pymupdf
from PIL import Image

MAX_SIZE = 5 * 1024 * 1024
MAX_PIXELS = 10_000_000
MAX_PAGES = 8


def validate_upload(file):
    if not 0 < file.size <= MAX_SIZE:
        raise ValueError("File size exceeds limit")
    suffix = Path(file.name).suffix.lower()
    data = file.read()
    file.seek(0)
    if suffix == ".pdf" and data.startswith(b"%PDF-"):
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if (
                doc.needs_pass
                or not 1 <= len(doc) <= MAX_PAGES
                or doc.xref_length() > 10000
                or doc.embfile_count()
            ):
                raise ValueError("Unsupported PDF")
            for page in doc:
                if (
                    page.rect.width * page.rect.height * 4 > MAX_PIXELS
                    or max(page.rect.width, page.rect.height) > 4000
                ):
                    raise ValueError("Oversize page")
                if any(img[2] * img[3] > MAX_PIXELS for img in page.get_images()):
                    raise ValueError("Oversize image")
        return suffix
    with Image.open(io.BytesIO(data)) as image:
        if (
            image.format != {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}.get(suffix)
            or image.width * image.height > MAX_PIXELS
            or getattr(image, "n_frames", 1) != 1
        ):
            raise ValueError("Unsupported image")
        image.verify()
    return suffix


def ocr(data):
    import cv2
    import numpy as np
    import pytesseract

    pixels = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
    _, clean = cv2.threshold(pixels, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    return pytesseract.image_to_string(clean, config="--psm 6", timeout=15)


def pages(path):
    if path.suffix != ".pdf":
        yield ocr(path.read_bytes())
        return
    with pymupdf.open(str(path)) as doc:
        for page in doc:
            text = page.get_text()
            yield (
                text
                if text.strip()
                else ocr(page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).tobytes("png"))
            )


UNITS = {
    "glucose": {"mg/dL", "mmol/L"},
    "hemoglobin": {"g/dL", "g/L"},
    "creatinine": {"mg/dL"},
    "sodium": {"mmol/L"},
    "potassium": {"mmol/L"},
}


def parse_lines(text):
    for line in text.splitlines():
        match = re.fullmatch(
            r"([A-Za-z]+)\s*:?\s+(\d{1,6}(?:\.\d{1,5})?)\s+([A-Za-z/]+)(?:\s+(\d{4}-\d\d-\d\d))?",
            line.strip(),
        )
        if not match:
            continue
        name, value, unit, stamp = match.groups()
        if unit not in UNITS.get(name.lower(), set()):
            continue
        try:
            measured = date.fromisoformat(stamp) if stamp else None
        except ValueError:
            continue
        if measured and measured > date.today():
            continue
        yield {
            "name": name,
            "value": value,
            "unit": unit,
            "measured": measured,
            "original": line,
        }
