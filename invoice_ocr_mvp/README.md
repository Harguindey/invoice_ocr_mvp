# Invoice OCR MVP

MVP: Subes una factura escaneada (PDF/JPG/PNG) y descargas un Excel con campos básicos extraídos por OCR.

## Requisitos del sistema
Necesitas instalar Tesseract OCR en el sistema.

### Ubuntu / Debian (Codespaces o Linux)
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-spa
