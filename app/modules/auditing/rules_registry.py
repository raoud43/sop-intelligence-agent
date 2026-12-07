import json
from pathlib import Path
from typing import Any

CRITERIA_PATH = Path(__file__).resolve().parents[3] / "config" / "audit_criteria.json"


def load_audit_criteria(path: Path = CRITERIA_PATH) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"ملف معايير الفحص غير موجود في المسار: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_flattened_checklist(path: Path = CRITERIA_PATH) -> list[dict[str, str]]:
    data = load_audit_criteria(path)
    items: list[dict[str, str]] = []

    for section in data.get("criteria", []):
        sec_id = section["id"]
        sec_title = section["title"]
        sub_items = section.get("sub_items", [])

        if not sub_items:
            items.append(
                {
                    "code": sec_id,
                    "section": sec_title,
                    "requirement": section.get("requirement", sec_title),
                    "notes_hint": "",
                }
            )
        else:
            for sub in sub_items:
                items.append(
                    {
                        "code": sub["code"],
                        "section": sec_title,
                        "requirement": sub["requirement"],
                        "notes_hint": sub.get("notes_hint", ""),
                    }
                )
    return items