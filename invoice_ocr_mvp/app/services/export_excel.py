from __future__ import annotations

from io import BytesIO
from typing import Dict

from openpyxl import Workbook


def build_invoice_xlsx_bytes(fields: Dict[str, str]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"

    headers = [
        "invoice_number",
        "date",
        "issuer",
        "receiver",
        "subtotal",
        "iva_rate",
        "iva_amount",
        "total",
        "currency",
        "description",
    ]
    ws.append(headers)
    ws.append([fields.get(h, "") for h in headers])

    ws2 = wb.create_sheet("OCR_Preview")
    ws2.append(["ocr_text_preview"])
    ws2.append([fields.get("ocr_text_preview", "")])

    bio = BytesIO()
    wb.save(bio)
    return bio.getvalue()
