"""Microsoft Office file handlers for Desktop Janitor."""

import os
from typing import Optional


def extract_docx_text(file_path: str, max_chars: int = 10000) -> str:
    """Extract text from a Word document (.docx)."""
    try:
        from docx import Document

        doc = Document(file_path)
        text_parts = []

        for para in doc.paragraphs:
            text_parts.append(para.text)
            if sum(len(p) for p in text_parts) > max_chars:
                break

        # Also get text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text for cell in row.cells)
                text_parts.append(row_text)
                if sum(len(p) for p in text_parts) > max_chars:
                    break

        content = "\n".join(text_parts)
        if len(content) > max_chars:
            content = content[:max_chars] + "\n... [truncated]"

        return content if content.strip() else "[Document appears to be empty]"

    except ImportError:
        return "[Word support requires python-docx: pip install python-docx]"
    except Exception as e:
        return f"[Error reading Word document: {e}]"


def extract_xlsx_text(file_path: str, max_rows: int = 100) -> str:
    """Extract text from an Excel spreadsheet (.xlsx)."""
    try:
        from openpyxl import load_workbook

        wb = load_workbook(file_path, read_only=True, data_only=True)
        text_parts = []

        for sheet_name in wb.sheetnames[:5]:  # Limit to first 5 sheets
            sheet = wb[sheet_name]
            text_parts.append(f"[Sheet: {sheet_name}]")

            row_count = 0
            for row in sheet.iter_rows(max_row=max_rows):
                row_values = []
                for cell in row:
                    if cell.value is not None:
                        row_values.append(str(cell.value))
                if row_values:
                    text_parts.append(" | ".join(row_values))
                    row_count += 1

            if row_count == 0:
                text_parts.append("(empty sheet)")
            text_parts.append("")

        wb.close()
        return "\n".join(text_parts) if text_parts else "[Spreadsheet appears to be empty]"

    except ImportError:
        return "[Excel support requires openpyxl: pip install openpyxl]"
    except Exception as e:
        return f"[Error reading Excel file: {e}]"


def extract_pptx_text(file_path: str) -> str:
    """Extract text from a PowerPoint presentation (.pptx)."""
    try:
        from pptx import Presentation

        prs = Presentation(file_path)
        text_parts = []

        for slide_num, slide in enumerate(prs.slides[:20], 1):  # Limit to 20 slides
            slide_text = [f"[Slide {slide_num}]"]

            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text)

            if len(slide_text) > 1:  # Has content beyond just the header
                text_parts.append("\n".join(slide_text))

        return "\n\n".join(text_parts) if text_parts else "[Presentation appears to be empty]"

    except ImportError:
        return "[PowerPoint support requires python-pptx: pip install python-pptx]"
    except Exception as e:
        return f"[Error reading PowerPoint file: {e}]"


def extract_office_text(file_path: str) -> Optional[str]:
    """
    Extract text from Microsoft Office files.

    Returns:
        Extracted text or None if not an Office file
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext in ('.docx', '.doc'):
        if ext == '.doc':
            return "[Old .doc format not supported - please convert to .docx]"
        return extract_docx_text(file_path)

    elif ext in ('.xlsx', '.xls'):
        if ext == '.xls':
            return "[Old .xls format not supported - please convert to .xlsx]"
        return extract_xlsx_text(file_path)

    elif ext in ('.pptx', '.ppt'):
        if ext == '.ppt':
            return "[Old .ppt format not supported - please convert to .pptx]"
        return extract_pptx_text(file_path)

    return None
