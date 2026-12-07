from collections import Counter
from pathlib import Path
from typing import Any
from docx import Document


def _extract_font_stats(doc: Document) -> dict[str, Any]:
    font_names: Counter[str] = Counter()
    font_sizes: Counter[float] = Counter()

    normal_style = doc.styles["Normal"] if "Normal" in doc.styles else None
    default_font = normal_style.font.name if (normal_style and normal_style.font.name) else None
    default_size = (
        round(normal_style.font.size.pt, 1)
        if (normal_style and normal_style.font.size)
        else None
    )

    def inspect_runs(paragraphs) -> None:
        for para in paragraphs:
            if not para.text.strip():
                continue
            p_font = para.style.font.name if (para.style and para.style.font.name) else default_font
            p_size = (
                round(para.style.font.size.pt, 1)
                if (para.style and para.style.font.size)
                else default_size
            )
            for run in para.runs:
                if not run.text.strip():
                    continue
                r_font = run.font.name or p_font or "غير محدد"
                r_size = round(run.font.size.pt, 1) if run.font.size else p_size
                font_names[r_font] += 1
                if r_size is not None:
                    font_sizes[r_size] += 1

    inspect_runs(doc.paragraphs)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                inspect_runs(cell.paragraphs)

    return {
        "default_style_font": default_font or "غير محدد",
        "default_style_size": default_size or "غير محدد",
        "detected_fonts": dict(font_names.most_common(5)),
        "detected_sizes_pt": {str(k): v for k, v in font_sizes.most_common(5)},
        "has_embedded_images": len(doc.inline_shapes) > 0,
        "embedded_images_count": len(doc.inline_shapes),
    }


def parse_docx_document(file_path: Path) -> dict[str, Any]:
    doc = Document(str(file_path))
    blocks: list[str] = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style_name = para.style.name if para.style else ""
        if style_name.startswith("Heading"):
            blocks.append(f"\n## {text}")
        else:
            blocks.append(text)

    for idx, table in enumerate(doc.tables, start=1):
        blocks.append(f"\n--- جدول رقم {idx} ---")
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            blocks.append(" | ".join(cells))

    full_text = "\n".join(blocks).strip()
    metadata = _extract_font_stats(doc)

    return {
        "text": full_text,
        "metadata": metadata,
    }