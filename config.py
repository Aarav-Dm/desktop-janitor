"""Configuration settings for Desktop Janitor."""

import os

# API Configuration
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# Model Configuration
MODEL = "claude-sonnet-4-20250514"
MAX_TOKENS = 1024

# File Type Configurations
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
TEXT_EXTENSIONS = {".txt", ".md", ".json", ".csv", ".log", ".py", ".js", ".html", ".css"}
PDF_EXTENSIONS = {".pdf"}
DOCUMENT_EXTENSIONS = {".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt"}

# Supported extensions for analysis
OFFICE_EXTENSIONS = {".docx", ".xlsx", ".pptx"}
SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | TEXT_EXTENSIONS | PDF_EXTENSIONS | OFFICE_EXTENSIONS

# Category mappings (Claude will suggest these)
DEFAULT_CATEGORIES = [
    "Finance/Receipts",
    "Finance/Invoices",
    "Finance/Statements",
    "Work/Documents",
    "Work/Presentations",
    "Personal/Photos",
    "Personal/Documents",
    "School/Assignments",
    "School/Notes",
    "Screenshots",
    "Downloads/Installers",
    "Downloads/Archives",
    "_Trash_Candidate"
]

# System prompt for Claude
SYSTEM_PROMPT = """You are an expert digital file organizer called "Desktop Janitor". You analyze files to understand their content and purpose, then suggest organized names and locations.

Your job is to:
1. Analyze the content to understand what the file actually is
2. Generate a concise, descriptive new filename using snake_case
3. Include dates in the filename if visible (format: YYYY_MM_DD or Mon_YYYY)
4. Assign an appropriate category folder

Category options:
- Finance/Receipts - for purchase receipts, order confirmations
- Finance/Invoices - for bills, invoices to pay
- Finance/Statements - for bank statements, tax documents
- Work/Documents - for work-related documents, contracts
- Work/Presentations - for slides, presentations
- Personal/Photos - for personal photographs
- Personal/Documents - for IDs, personal records
- School/Assignments - for homework, assignments
- School/Notes - for lecture notes, study materials
- Screenshots - for screen captures
- Downloads/Installers - for software installers, setup files
- Downloads/Archives - for zip files, compressed archives
- _Trash_Candidate - for blurry images, accidental screenshots, duplicates, or truly useless files

IMPORTANT: Return ONLY a valid JSON object with these exact keys:
{
    "reasoning": "Brief explanation of what you identified in the file",
    "new_name": "suggested_filename_with_extension",
    "category": "Category/Subcategory"
}

Do not include markdown code blocks, explanations, or any text outside the JSON object."""

# User prompt template
USER_PROMPT_TEMPLATE = """Analyze this file and suggest an organized name and category.

Current filename: {filename}

Based on the content, return a JSON object with:
- reasoning: What you identified in this file
- new_name: A better, descriptive filename (keep the same extension)
- category: The best category folder from the options provided"""
