import json
from pathlib import Path

TEMPLATES_PATH = Path("app/data/templates.json")


def load_templates() -> dict:
    if not TEMPLATES_PATH.exists():
        return {}
    try:
        return json.loads(TEMPLATES_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_templates(data: dict) -> None:
    TEMPLATES_PATH.parent.mkdir(parents=True, exist_ok=True)
    TEMPLATES_PATH.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def get_template_for_issuer(issuer: str) -> dict:
    templates = load_templates()
    return templates.get(issuer, {})


def save_template_for_issuer(issuer: str, fields: dict) -> None:
    templates = load_templates()

    templates[issuer] = {
        "receiver": fields.get("receiver", ""),
        "iva_rate": fields.get("iva_rate", ""),
        "currency": fields.get("currency", ""),
    }

    save_templates(templates)
