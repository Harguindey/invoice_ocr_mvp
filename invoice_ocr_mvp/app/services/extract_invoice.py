from __future__ import annotations

import re
from typing import Dict, List


BAD_WORDS = [
    "FACTURA", "ENVIAR", "IVA", "SUBTOTAL", "TOTAL", "BASE",
    "N°", "Nº", "FECHA", "PAGO", "FORMA"
]

ADDRESS_WORDS = [
    "CALLE", "CARRERA", "CARRETERA", "AV", "AVENIDA",
    "PLAZA", "CAMINO", "CP"
]

BANK_WORDS = [
    "BANCO", "BANK", "IBAN", "SWIFT", "BIC"
]


def _norm(s: str) -> str:
    s = s or ""
    s = s.replace("\r", "")
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def _get_lines(text: str) -> List[str]:
    return [ln.strip() for ln in (text or "").split("\n") if ln.strip()]


def _normalize_amount(a: str) -> float:
    if not a:
        return 0.0
    a = re.sub(r"[^\d,\.]", "", a)
    if "," in a and a.count(",") == 1:
        a = a.replace(".", "").replace(",", ".")
    try:
        return float(a)
    except ValueError:
        return 0.0


def _looks_like_name(s: str) -> bool:
    up = s.upper()
    if any(w in up for w in BAD_WORDS):
        return False
    if any(w in up for w in ADDRESS_WORDS):
        return False
    if any(w in up for w in BANK_WORDS):
        return False
    if re.search(r"\d", s):
        return False
    return bool(re.search(r"[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+", s))


def extract_invoice_fields(ocr_text: str) -> Dict[str, str]:
    raw = ocr_text or ""
    lines = _get_lines(raw)
    text = _norm(raw)

    total_lines = len(lines)

    # -------------------------
    # Nº FACTURA
    # -------------------------
    invoice_number = ""
    m = re.search(r"\b[A-Z]{1,4}-\d{1,6}\b", text)
    if m:
        invoice_number = m.group(0)

    # -------------------------
    # FECHA
    # -------------------------
    date = ""
    m = re.search(r"\b\d{1,2}[\/\-.]\d{1,2}[\/\-.]\d{2,4}\b", text)
    if m:
        date = m.group(0).replace("-", "/").replace(".", "/")

    # -------------------------
    # EMISOR (primer bloque)
    # -------------------------
    issuer = ""
    for ln in lines[: int(total_lines * 0.3)]:
        if _looks_like_name(ln):
            issuer = ln
            break

    # -------------------------
    # RECEPTOR (antes de líneas de pago)
    # -------------------------
    receiver = ""
    for ln in lines[: int(total_lines * 0.6)]:
        if ln == issuer:
            continue
        if _looks_like_name(ln):
            receiver = ln
            break

    # -------------------------
    # SUBTOTAL
    # -------------------------
    subtotal = 0.0
    m = re.search(r"(SUBTOTAL|BASE.*IMPONIBLE)\s*([0-9][0-9\.,]*)", raw, re.I)
    if m:
        subtotal = _normalize_amount(m.group(2))

    # -------------------------
    # IVA %
    # -------------------------
    iva_rate = 0.0
    m = re.search(r"IVA\s*([0-9]{1,2}(?:[.,][0-9]{1,2})?)\s*%", raw, re.I)
    if m:
        iva_rate = float(m.group(1).replace(",", "."))

    # -------------------------
    # TOTAL
    # -------------------------
    total = 0.0
    m = re.search(r"TOTAL\s*([0-9][0-9\.,]*)", raw, re.I)
    if m:
        total = _normalize_amount(m.group(1))

    # -------------------------
    # LÓGICA CONTABLE
    # -------------------------
    iva_amount = 0.0
    if total > subtotal:
        iva_amount = round(total - subtotal, 2)
    elif subtotal > 0 and iva_rate > 0:
        iva_amount = round(subtotal * iva_rate / 100, 2)
        total = round(subtotal + iva_amount, 2)

    # -------------------------
    # MONEDA
    # -------------------------
    currency = "EUR" if "€" in raw or "EUR" in raw.upper() else ""

    return {
        "invoice_number": invoice_number,
        "date": date,
        "issuer": issuer,
        "receiver": receiver,
        "subtotal": f"{subtotal:.2f}" if subtotal else "",
        "iva_rate": f"{iva_rate:.1f}" if iva_rate else "",
        "iva_amount": f"{iva_amount:.2f}" if iva_amount else "",
        "total": f"{total:.2f}" if total else "",
        "currency": currency,
        "description": "",
        "ocr_text_preview": "\n".join(lines[:200]),
    }
