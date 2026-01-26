import re
from typing import Any, Dict, List, Optional


# ----------------------------
# Helpers
# ----------------------------
def _strip(s: str) -> str:
    return (s or "").strip()


def _raw_lines(text: str) -> List[str]:
    # Mantiene espacios internos (importante para detectar columnas)
    return [ln.rstrip("\n") for ln in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")]


def _clean_text_line(s: str) -> str:
    s = _strip(s)
    # limpia basura típica de OCR
    s = re.sub(r"^[\'\“\”\‘\’\-\—\:\;\|]+", "", s).strip()
    return s


def _norm_space(s: str) -> str:
    s = _strip(s)
    s = re.sub(r"[ \t]+", " ", s)
    return s


def _looks_like_header(ln: str) -> bool:
    return bool(re.search(r"^(De|From|Cobrar\s*a|Bill\s*To|Envie\s*a|Enviar\s*a|Ship\s*To)\b", ln, re.IGNORECASE))


def _normalize_money(s: str) -> str:
    """
    Normaliza importes OCR:
    - Corrige O->0 dentro de números (8,48O.00)
    - Devuelve formato con punto decimal, sin separadores de miles
    """
    s = _strip(s)
    if not s:
        return ""

    # Corrige 'O' por '0' solo si está en contexto numérico
    s = re.sub(r"(?<=\d)O(?=\d)", "0", s)
    s = re.sub(r"(?<=\d)O(?=[.,]\d)", "0", s)
    s = re.sub(r"(?<=\d)O(?=$)", "0", s)

    # Extrae un candidato monetario robusto
    m = re.search(r"\b\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})\b", s)
    if not m:
        return ""

    v = m.group(0)

    # Si tiene ambos separadores, asumimos el último es decimal
    # Ej: 8,480.00 -> miles=, decimal=.
    #     8.480,00 -> miles=. decimal=,
    if "," in v and "." in v:
        if v.rfind(".") > v.rfind(","):
            # decimal = .
            v = v.replace(",", "")
        else:
            # decimal = ,
            v = v.replace(".", "").replace(",", ".")
    else:
        # solo uno: si termina en ,dd -> decimal
        if re.search(r",\d{2}$", v):
            v = v.replace(".", "").replace(",", ".")
        elif re.search(r"\.\d{2}$", v):
            v = v.replace(",", "")
        else:
            # raro, lo dejamos
            pass

    return v


def _find_first(patterns: List[str], text: str) -> str:
    for pat in patterns:
        m = re.search(pat, text or "", re.IGNORECASE)
        if m:
            if m.groups():
                for g in m.groups():
                    if g:
                        return _norm_space(g)
            return _norm_space(m.group(0))
    return ""


def _detect_currency(text: str) -> str:
    t = (text or "").upper()
    if "USD" in t or "$" in t:
        return "USD"
    if "EUR" in t or "€" in t:
        return "EUR"
    return "EUR"


# ----------------------------
# Column block extraction: "De .... Cobrar a"
# ----------------------------
def _extract_two_column_blocks(raw: List[str]) -> Dict[str, str]:
    """
    Busca una línea que contenga 'De' y 'Cobrar a' (en dos columnas) y extrae:
    - issuer: columna izquierda bajo "De"
    - receiver: columna derecha bajo "Cobrar a"
    Se detiene al encontrar "Envie a / Ship To / Enviar a" o una sección distinta.
    """
    issuer_parts: List[str] = []
    receiver_parts: List[str] = []

    header_idx: Optional[int] = None
    for i, ln in enumerate(raw):
        if re.search(r"\bDe\b", ln, re.IGNORECASE) and re.search(r"Cobrar\s*a\b", ln, re.IGNORECASE):
            header_idx = i
            break

    if header_idx is None:
        return {"issuer": "", "receiver": ""}

    # A partir de la siguiente línea, intentamos separar por "muchos espacios"
    for j in range(header_idx + 1, len(raw)):
        ln = raw[j]
        if not _strip(ln):
            continue

        # stop conditions
        if re.search(r"\bEnvie\s*a\b|\bEnviar\s*a\b|\bShip\s*To\b", ln, re.IGNORECASE):
            break
        if re.search(r"\bInstrucciones\s+de\s+pago\b|\bSubtotal\b|\bTotal\b|\bNotas\b", ln, re.IGNORECASE):
            break

        # Split por 3+ espacios (columna izquierda / derecha)
        parts = re.split(r"\s{3,}", ln.strip("\n"))
        if len(parts) >= 2:
            left = _clean_text_line(parts[0])
            right = _clean_text_line(parts[1])
        else:
            # Si no hay separación clara, lo consideramos izquierda (mejor que mezclar)
            left = _clean_text_line(parts[0])
            right = ""

        if left and not _looks_like_header(left):
            issuer_parts.append(left)
        if right and not _looks_like_header(right):
            receiver_parts.append(right)

    return {
        "issuer": _norm_space(" ".join(issuer_parts)),
        "receiver": _norm_space(" ".join(receiver_parts)),
    }


# ----------------------------
# Main parser
# ----------------------------
def parse_invoice_fields(ocr_text: str) -> Dict[str, Any]:
    text = ocr_text or ""
    raw = _raw_lines(text)
    compact = _norm_space(" ".join([_clean_text_line(x) for x in raw if _strip(x)]))

    # 1) Número factura / invoice / order
    invoice_no = _find_first(
        [
            r"(?:Invoice\s*No\.?|N[ºo]\s*de\s*factura|N[ºo]\s*factura|Factura)\s*[:#]?\s*([A-Z0-9\-\/]{2,})",
            r"(?:Orden\s*de\s*compra\s*n[uú]mero|Order\s*(?:No\.?|Number))\s*[:#]?\s*([A-Z0-9\-\/]{2,})",
        ],
        compact,
    )
    if not invoice_no:
        # a veces solo hay "001"
        m = re.search(r"(^|\n)\s*(\d{3,6})\s*($|\n)", text)
        if m:
            invoice_no = _strip(m.group(2))

    # 2) Fecha
    date = _find_first(
        [
            r"\b(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})\b",
            r"\b(\d{1,2}\s+de\s+[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+?\s+de\s+\d{4})\b",
        ],
        compact,
    )

    # 3) Emisor/Receptor por columnas si existe "De .... Cobrar a"
    col = _extract_two_column_blocks(raw)
    issuer = col["issuer"]
    receiver = col["receiver"]

    # Fallbacks (para plantillas ES tipo FACTURAR A / ENVIAR A)
    if not issuer:
        issuer = ""  # aquí podrías implementar otro extractor por "Emisor", si lo necesitas
    if not receiver:
        receiver = ""  # idem

    # 4) Moneda
    currency = _detect_currency(compact)

    # 5) Subtotal / IVA / Total (normalizados)
    subtotal = _normalize_money(
        _find_first(
            [r"(?:Subtotal|Total\s*parcial|Total\s*parciat)\s*[:\-]?\s*(\d[\d.,O]{2,})"],
            compact,
        )
    )

    iva_amount = _normalize_money(
        _find_first(
            [r"(?:Impuesto\s*de\s*venta|IVA\s*importe|Tax\s*amount)\s*[:\-]?\s*(\d[\d.,O]{2,})"],
            compact,
        )
    )

    # Total: prioriza "Total:" / "Saldo adeudado" / "Amount due"
    total = _normalize_money(
        _find_first(
            [r"(?:Saldo\s*adeudado|Amount\s*due|Total)\s*[:\-]?\s*(\d[\d.,O]{2,})"],
            compact,
        )
    )

    # IVA % (si aparece)
    iva_pct = _find_first(
        [
            r"\b(?:IVA|Tax)\s*[: ]?\s*(\d{1,2}(?:[.,]\d{1,2})?)\s*%?\b",
        ],
        compact,
    )

    # 6) Line items (MVP): líneas tipo:
    # Prototipo 20,230,450.00 2000 20.50% 20.50% 20,230,450.00
    line_items: List[Dict[str, str]] = []
    for ln in raw:
        ln2 = _clean_text_line(ln)
        if not ln2:
            continue
        m = re.search(
            r"^(.+?)\s+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2}))\s+(\d{1,6})\s+(\d{1,2}(?:[.,]\d{1,2})?)%\s+(\d{1,2}(?:[.,]\d{1,2})?)%\s+(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2}))$",
            _norm_space(ln),
        )
        if m:
            desc = _norm_space(m.group(1))
            unit_price = _normalize_money(m.group(2))
            qty = _strip(m.group(3))
            amount = _normalize_money(m.group(6))
            line_items.append({"qty": qty, "description": desc, "unit_price": unit_price, "amount": amount})

    return {
        "invoice_no": invoice_no,
        "date": date,
        "issuer": issuer,
        "receiver": receiver,
        "subtotal": subtotal,
        "iva_pct": iva_pct,
        "iva_amount": iva_amount,
        "total": total,
        "currency": currency,
        "line_items": line_items,
    }
