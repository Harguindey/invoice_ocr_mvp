import os
import tempfile
from typing import Any, Dict, List

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services.ocr import ocr_file_to_text
from app.services.parser import parse_invoice_fields
from app.services.excel import build_invoice_excel

router = APIRouter()


class LineItem(BaseModel):
    qty: str = ""
    description: str = ""
    unit_price: str = ""
    amount: str = ""


class ExcelRequest(BaseModel):
    invoice_no: str = ""
    date: str = ""
    issuer: str = ""
    issuer_tax_id: str = ""          # <-- NUEVO (no rompe nada)
    receiver: str = ""
    receiver_tax_id: str = ""        # <-- NUEVO (no rompe nada)
    subtotal: str = ""
    iva_pct: str = ""
    iva_amount: str = ""
    total: str = ""
    currency: str = "EUR"
    line_items: List[LineItem] = Field(default_factory=list)


@router.post("/api/parse-invoice")
async def parse_invoice(
    file: UploadFile = File(...),
    debug: bool = Query(False, description="Si true, devuelve también un extracto del texto OCR"),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No se recibió archivo.")

    ext = os.path.splitext(file.filename.lower())[1]
    if ext not in [".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".pdf"]:  # <-- AÑADIDO PDF
        raise HTTPException(
            status_code=400,
            detail="Formato no soportado. Sube una imagen (PNG/JPG/WebP/TIFF) o PDF.",
        )

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name

        ocr_text = ocr_file_to_text(tmp_path, prefer_lang="spa+eng")

        # <-- RECOMENDADO: error semántico si OCR está vacío
        if not ocr_text or len(ocr_text.strip()) < 20:
            raise HTTPException(status_code=422, detail="No se pudo extraer texto útil del documento.")

        data = parse_invoice_fields(ocr_text)

        if debug:
            data["_debug_ocr_excerpt"] = (ocr_text or "")[:2000]

        return data

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        try:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass


@router.post("/api/download-excel")
async def download_excel(payload: ExcelRequest):
    data: Dict[str, Any] = payload.model_dump()
    xls_bytes = build_invoice_excel(data)

    filename = f"invoice_{payload.invoice_no or 'result'}.xlsx"
    return StreamingResponse(
        iter([xls_bytes]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
