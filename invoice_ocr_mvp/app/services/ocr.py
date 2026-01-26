from __future__ import annotations

import os
from typing import Optional

import cv2
import pytesseract


def _preprocess_for_ocr(image_path: str) -> "cv2.Mat":
    """
    Preprocesado simple pero efectivo para facturas:
    - Grises
    - Reescalado x2
    - Reducción de ruido
    - Binarización (Otsu)
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"No se pudo leer la imagen: {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Reescalar para mejorar OCR (muchas facturas vienen pequeñas)
    gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

    # Suavizado ligero para reducir ruido
    gray = cv2.GaussianBlur(gray, (3, 3), 0)

    # Binarización
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return bw


def _choose_lang(prefer_lang: str = "spa") -> str:
    # Preferimos spa, pero si no existe, caemos a eng
    try:
        langs = pytesseract.get_languages(config="")
    except Exception:
        langs = []

    if prefer_lang in langs:
        return prefer_lang
    if "spa" in langs:
        return "spa"
    return "eng"


def ocr_file_to_text(image_path: str, prefer_lang: str = "spa") -> str:
    """
    OCR robusto:
    - Preprocesa imagen
    - Usa Tesseract con configuración estable para documentos
    """
    lang = _choose_lang(prefer_lang)

    # PSM:
    # 6 = bloque de texto uniforme (suele ir bien para facturas)
    # 4 = columnas (a veces mejor)
    # Aquí empezamos con 6.
    config = "--oem 3 --psm 6 -c preserve_interword_spaces=1"

    bw = _preprocess_for_ocr(image_path)
    text = pytesseract.image_to_string(bw, lang=lang, config=config)

    # Normalización mínima
    return (text or "").strip()
