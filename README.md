# 🧹 Desktop Janitor

**AI-Powered File Organizer using Claude's Vision & Intelligence**

Desktop Janitor scans your messy folders, uses Claude to understand what each file actually *is*, and then intelligently organizes them with proper names and categories.

## ✨ Features

- **Vision Analysis**: Uses Claude's vision capabilities to understand images, screenshots, receipts, etc.
- **Text Analysis**: Reads documents, PDFs, and text files to understand their content
- **Office Support**: Analyzes Word (.docx), Excel (.xlsx), and PowerPoint (.pptx) files
- **Smart Naming**: Generates semantic filenames (e.g., `IMG_2025.png` → `Receipt_Starbucks_Nov_2025.png`)
- **Category Sorting**: Automatically categorizes files into folders like `Finance/Receipts`, `Work/Documents`, etc.
- **Trash Detection**: Identifies garbage files (blurry screenshots, duplicates) and suggests them for deletion
- **Dry Run Mode**: Preview all changes before committing
- **Session Reports**: Generates a markdown report summarizing what was organized
- **GUI Mode**: Modern graphical interface with file cards and batch operations

## 🚀 Quick Start

### 1. Setup

```bash
# Clone/navigate to the project
cd desktop-janitor

# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Set your API Key

```bash
# On Windows (PowerShell):
$env:ANTHROPIC_API_KEY="your-api-key-here"

# On Windows (CMD):
set ANTHROPIC_API_KEY=your-api-key-here

# On Mac/Linux:
export ANTHROPIC_API_KEY="your-api-key-here"
```

Get your API key at: https://console.anthropic.com/

### 3. Run It!

#### Command Line Interface
```bash
# Dry run (preview only - recommended first!)
python janitor.py ~/Downloads

# Actually organize files (with confirmation prompts)
python janitor.py ~/Downloads --live

# Auto-confirm everything (YOLO mode)
python janitor.py ~/Downloads --live --yes

# Organize into a different folder
python janitor.py ~/Desktop -o ~/Organized

# Include subdirectories
python janitor.py ~/Downloads -r
```

#### Graphical Interface (Recommended!)
```bash
python janitor.py --gui
```

## 🖥️ GUI Features

The graphical interface provides a modern, user-friendly experience:

- **File Cards**: Each file is displayed as a card with thumbnail preview
- **Individual Approval**: Click ✓ Approve or ✗ Skip for each file
- **Bulk Actions**:
  - **Analyze All**: Send all files to Claude for analysis
  - **Approve All**: Accept all suggestions at once
  - **Reject All**: Skip all files
  - **Move Files**: Execute all approved moves
- **Real-time Status**: See analysis progress and results live
- **Dark Theme**: Easy on the eyes during those late-night cleanup sessions

![GUI Screenshot](screenshots/gui.png)

## 📖 CLI Usage

```
usage: janitor.py [-h] [-o OUTPUT] [--live] [-y] [-r] [--no-report] [--gui] [target]

🧹 Desktop Janitor - AI-Powered File Organizer

positional arguments:
  target                Directory to scan and organize (not required with --gui)

options:
  -h, --help            show this help message and exit
  -o OUTPUT, --output OUTPUT
                        Output directory for organized files (default: same as target)
  --live                Actually move files (default is dry-run mode)
  -y, --yes             Auto-confirm all actions (use with --live)
  -r, --recursive       Scan subdirectories recursively
  --no-report           Don't generate the summary report
  --gui                 Launch the graphical user interface
```

## 📁 Default Categories

| Category | Description |
|----------|-------------|
| `Finance/Receipts` | Purchase receipts, order confirmations |
| `Finance/Invoices` | Bills, invoices to pay |
| `Finance/Statements` | Bank statements, tax documents |
| `Work/Documents` | Work-related documents, contracts |
| `Work/Presentations` | Slides, presentations |
| `Personal/Photos` | Personal photographs |
| `Personal/Documents` | IDs, personal records |
| `School/Assignments` | Homework, assignments |
| `School/Notes` | Lecture notes, study materials |
| `Screenshots` | Screen captures |
| `Downloads/Installers` | Software installers |
| `Downloads/Archives` | Zip files, compressed archives |
| `_Trash_Candidate` | Blurry images, duplicates, garbage |

## 🔧 Supported File Types

| Type | Extensions |
|------|------------|
| **Images** | `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`, `.bmp` |
| **Documents** | `.txt`, `.md`, `.json`, `.csv`, `.log`, `.pdf` |
| **Microsoft Office** | `.docx`, `.xlsx`, `.pptx` |
| **Code** | `.py`, `.js`, `.html`, `.css` |

## 📊 Example Output

```
╔═══════════════════════════════════════════════════════════╗
║     🧹 DESKTOP JANITOR - AI-Powered File Organizer 🧹     ║
╚═══════════════════════════════════════════════════════════╝

Target folder: /Users/you/Downloads
Output folder: /Users/you/Downloads
Mode: 🔍 Dry Run

Found 5 files to analyze

📄 File: IMG_4521.jpg
   Size: 2.3 MB | Type: image
   ✨ Analysis: This is a receipt from Starbucks dated November 15, 2025
   🧾  Category: Finance/Receipts
   📝 New name: receipt_starbucks_2025_11_15.jpg
   📍 Target location: /Users/you/Downloads/Finance/Receipts/receipt_starbucks_2025_11_15.jpg
   🔄  Operation: MOVE + RENAME
   (Dry run - no changes made)

📄 File: Screenshot 2025-01-05 at 10.23.45.png
   Size: 156 KB | Type: image
   ✨ Analysis: Accidental screenshot of desktop with no useful content
   🗑️  Category: _Trash_Candidate
   📝 New name: screenshot_desktop_empty_2025_01_05.png
   📍 Target location: /Users/you/Downloads/_Trash_Candidate/screenshot_desktop_empty_2025_01_05.png
   🔄  Operation: MOVE + RENAME
   ...
```

## 🏆 Hackathon Features

1. **GUI with File Cards**: Visual interface showing thumbnails and AI suggestions
2. **Batch Operations**: Approve/reject all files with one click
3. **The "Desperation" Folder**: Files Claude identifies as truly useless go to `_Trash_Candidate`
4. **Session Reports**: Generates `JANITOR_REPORT.md` with:
   - Summary statistics
   - Categories breakdown
   - All actions taken
   - Fun achievement messages

## 🛡️ Safety First

- **Dry Run by Default**: No files are moved unless you use `--live`
- **Confirmation Prompts**: Each action requires explicit approval (unless `--yes`)
- **Name Conflict Handling**: Automatically appends numbers to avoid overwrites
- **Original Paths Logged**: The report tracks where each file came from

## 🔌 Dependencies

- `anthropic` - Claude AI API
- `pypdf` - PDF text extraction
- `Pillow` - Image processing
- `rich` - Beautiful terminal output
- `python-docx` - Word document support
- `openpyxl` - Excel spreadsheet support
- `python-pptx` - PowerPoint support

## 📝 License

MIT License - Use it, modify it, make your desktop beautiful!

---

*Built for the Claude Hackathon 2025* 🤖
