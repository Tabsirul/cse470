import os
import tempfile
from pathlib import Path

from fastapi import UploadFile

from app.services.transcript_rules import MAX_IMAGE_SIZE


class OcrUnavailableError(Exception):
    pass


_engine = None  # created on the first scan, then reused (loading it is slow)


def read_upload(upload: UploadFile) -> bytes:
    # read one byte more than allowed, so we can tell when a file is too big
    return upload.file.read(MAX_IMAGE_SIZE + 1)


def read_text(image_bytes: bytes, file_name: str) -> str:
    """Run the OCR engine on the image and give back all the text it found."""
    global _engine
    try:
        from rapidocr import RapidOCR
    except ImportError as exc:
        raise OcrUnavailableError(
            "OCR is not installed on the server. Run: pip install rapidocr onnxruntime"
        ) from exc
    if _engine is None:
        _engine = RapidOCR()

    # the engine reads from a file, so use a temporary one and always delete it afterwards
    with tempfile.NamedTemporaryFile(suffix=Path(file_name).suffix.lower(), delete=False) as handle:
        handle.write(image_bytes)
        path = handle.name
    try:
        result = _engine(path)
    finally:
        os.remove(path)

    return "\n".join(getattr(result, "txts", None) or ())