"""File handling utilities for Desktop Janitor."""

import base64
import os
from pathlib import Path
from typing import Optional, Tuple

from config import IMAGE_EXTENSIONS, TEXT_EXTENSIONS, PDF_EXTENSIONS, OFFICE_EXTENSIONS, SUPPORTED_EXTENSIONS


def get_file_extension(file_path: str) -> str:
    """Get lowercase file extension."""
    return Path(file_path).suffix.lower()


def is_supported_file(file_path: str) -> bool:
    """Check if file type is supported for analysis."""
    ext = get_file_extension(file_path)
    return ext in SUPPORTED_EXTENSIONS


def get_file_type(file_path: str) -> str:
    """Determine the type of file for processing."""
    ext = get_file_extension(file_path)

    if ext in IMAGE_EXTENSIONS:
        return "image"
    elif ext in TEXT_EXTENSIONS:
        return "text"
    elif ext in PDF_EXTENSIONS:
        return "pdf"
    elif ext in OFFICE_EXTENSIONS:
        return "office"
    else:
        return "unknown"


def get_media_type(file_path: str) -> str:
    """Get the MIME type for an image file."""
    ext = get_file_extension(file_path)

    media_types = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp"
    }

    return media_types.get(ext, "image/jpeg")


def encode_image_to_base64(file_path: str) -> str:
    """Encode an image file to base64 string."""
    with open(file_path, "rb") as image_file:
        return base64.standard_b64encode(image_file.read()).decode("utf-8")


def read_text_file(file_path: str, max_chars: int = 10000) -> str:
    """Read text content from a file, truncating if too long."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(max_chars)
            if len(content) == max_chars:
                content += "\n... [truncated]"
            return content
    except Exception as e:
        return f"[Error reading file: {e}]"


def extract_pdf_text(file_path: str, max_pages: int = 3) -> str:
    """Extract text from the first few pages of a PDF."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        text_parts = []

        for i, page in enumerate(reader.pages[:max_pages]):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(f"[Page {i+1}]\n{page_text}")

        if not text_parts:
            return "[PDF contains no extractable text - may be image-based]"

        return "\n\n".join(text_parts)

    except ImportError:
        return "[PDF support requires pypdf: pip install pypdf]"
    except Exception as e:
        return f"[Error reading PDF: {e}]"


def prepare_file_content(file_path: str) -> Tuple[str, Optional[str], Optional[str]]:
    """
    Prepare file content for Claude analysis.

    Returns:
        Tuple of (file_type, content_or_base64, media_type)
        - For images: ("image", base64_string, media_type)
        - For text/pdf: ("text", text_content, None)
    """
    file_type = get_file_type(file_path)

    if file_type == "image":
        base64_data = encode_image_to_base64(file_path)
        media_type = get_media_type(file_path)
        return ("image", base64_data, media_type)

    elif file_type == "text":
        content = read_text_file(file_path)
        return ("text", content, None)

    elif file_type == "pdf":
        content = extract_pdf_text(file_path)
        return ("text", content, None)

    elif file_type == "office":
        from office_handlers import extract_office_text
        content = extract_office_text(file_path)
        return ("text", content, None)

    else:
        return ("unknown", None, None)


def get_file_size_str(file_path: str) -> str:
    """Get human-readable file size."""
    size = os.path.getsize(file_path)

    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024

    return f"{size:.1f} TB"


def scan_directory(directory: str, recursive: bool = False) -> list:
    """
    Scan a directory for supported files.

    Returns list of (file_path, file_name, file_size) tuples.
    """
    directory = Path(directory)
    files = []

    if not directory.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    pattern = "**/*" if recursive else "*"

    for file_path in directory.glob(pattern):
        if file_path.is_file() and is_supported_file(str(file_path)):
            files.append((
                str(file_path),
                file_path.name,
                get_file_size_str(str(file_path))
            ))

    return sorted(files, key=lambda x: x[1].lower())
