from __future__ import annotations

from pathlib import Path
from typing import List

import fitz  # PyMuPDF
from PIL import Image


def load_document_as_images(path: Path) -> List[Image.Image]:
    """
    Convierte PDF a imágenes (una por página) o carga imagen directa.
    - Para PDF usamos PyMuPDF para evitar depender de poppler.
    """
    suffix = path.suffix.lower()

    if suffix in [".png", ".jpg", ".jpeg"]:
        return [Image.open(path).convert("RGB")]

    if suffix != ".pdf":
        raise ValueError("Formato no soportado. Usa PDF/JPG/PNG.")

    doc = fitz.open(str(path))
    images: List[Image.Image] = []

    # Render a ~300 DPI: 72dpi base -> zoom = 300/72
    zoom = 300 / 72
    mat = fitz.Matrix(zoom, zoom)

    for page in doc:
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        images.append(img)

    doc.close()
    return images
