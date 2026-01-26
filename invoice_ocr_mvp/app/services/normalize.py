from __future__ import annotations

import re
from typing import Dict


def _norm_amount(a: str) -> str:
    a = (a or "").strip()
    if not a:
        return ""
    a = re.sub(r"\s+", "", a)
    if "," in a and a.count(",") == 1:
        a = a.replace(".", "").replace(",", ".")
    a = a.replace("€", "").replace("$", "").replace("£", "")
    return a


def normalize_invoice_fields(fields: Dict[str, str]) -> Dict[str, str]:
    out = dict(fields)

    # Fecha
    date = (out.get("date", "") or "").strip()
    if date:
        date = date.replace("-", "/").replace(".", "/")
    out["date"] = date

    # Importes
    for k in ["subtotal", "iva_amount", "total"]:
        out[k] = _norm_amount(out.get(k, ""))

    # IVA rate
    iva_rate = (out.get("iva_rate", "") or "").strip().replace(",", ".")
    out["iva_rate"] = iva_rate

    # Texto
    for k in ["issuer", "receiver", "invoice_number", "currency", "description"]:
        out[k] = (out.get(k, "") or "").strip()

    # OCR preview
    out["ocr_text_preview"] = out.get("ocr_text_preview", "") or ""

    return out
