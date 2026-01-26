from io import BytesIO
from typing import Any, Dict, List

from openpyxl import Workbook
from openpyxl.utils import get_column_letter


def build_invoice_excel(data: Dict[str, Any]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"

    # Cabecera
    ws["A1"] = "Invoice No"
    ws["B1"] = data.get("invoice_no", "")
    ws["D1"] = "Date"
    ws["E1"] = data.get("date", "")

    ws["A3"] = "Issuer"
    ws["B3"] = data.get("issuer", "")
    ws["A4"] = "Receiver"
    ws["B4"] = data.get("receiver", "")

    ws["A6"] = "Subtotal"
    ws["B6"] = data.get("subtotal", "")
    ws["D6"] = "IVA %"
    ws["E6"] = data.get("iva_pct", "")
    ws["A7"] = "IVA amount"
    ws["B7"] = data.get("iva_amount", "")
    ws["D7"] = "Total"
    ws["E7"] = data.get("total", "")
    ws["A8"] = "Currency"
    ws["B8"] = data.get("currency", "EUR")

    # Tabla líneas
    start_row = 10
    ws[f"A{start_row}"] = "Qty"
    ws[f"B{start_row}"] = "Description"
    ws[f"D{start_row}"] = "Unit Price"
    ws[f"E{start_row}"] = "Amount"

    line_items: List[Dict[str, str]] = data.get("line_items") or []
    r = start_row + 1
    for it in line_items:
        ws[f"A{r}"] = it.get("qty", "")
        ws[f"B{r}"] = it.get("description", "")
        ws[f"D{r}"] = it.get("unit_price", "")
        ws[f"E{r}"] = it.get("amount", "")
        r += 1

    # Ajustes anchos
    widths = {1: 10, 2: 55, 3: 3, 4: 14, 5: 14}
    for col_idx, w in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    bio = BytesIO()
    wb.save(bio)
    return bio.getvalue()
