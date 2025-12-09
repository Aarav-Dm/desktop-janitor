#!/usr/bin/env python3
"""
Desktop Janitor GUI - Modern CustomTkinter Interface

A beautiful, modern graphical interface for the Desktop Janitor AI-powered file organizer.
Built with CustomTkinter for native-looking widgets and High-DPI support.
"""

import os
import sys
import shutil
import threading
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass
from typing import List, Optional, Callable

import customtkinter as ctk
from PIL import Image, ImageTk

from config import ANTHROPIC_API_KEY, SUPPORTED_EXTENSIONS
from file_handlers import scan_directory, get_file_type, get_file_size_str
from analyzer import analyze_file, AnalysisResult


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_category_emoji(category: str) -> str:
    """Get emoji based on file category."""
    category_lower = category.lower()

    # Finance categories
    if "receipt" in category_lower:
        return "🧾"
    elif "invoice" in category_lower:
        return "📃"
    elif "statement" in category_lower or "finance" in category_lower:
        return "💰"

    # Work categories
    elif "work" in category_lower and "document" in category_lower:
        return "💼"
    elif "presentation" in category_lower:
        return "📊"

    # Personal categories
    elif "photo" in category_lower:
        return "📸"
    elif "personal" in category_lower:
        return "👤"

    # School categories
    elif "assignment" in category_lower or "homework" in category_lower:
        return "📝"
    elif "notes" in category_lower or "school" in category_lower:
        return "📚"

    # Tech categories
    elif "screenshot" in category_lower:
        return "📷"
    elif "installer" in category_lower:
        return "💿"
    elif "archive" in category_lower:
        return "🗜️"

    # Trash
    elif "trash" in category_lower:
        return "🗑️"

    # Default
    else:
        return "📁"


def get_operation_type(original_path: str, target_path: str, original_name: str, new_name: str) -> tuple:
    """Determine if operation is Rename, Move, or Both. Returns (label, emoji)."""
    original_dir = str(Path(original_path).parent)
    target_dir = str(Path(target_path).parent)

    name_changed = original_name != new_name
    location_changed = original_dir != target_dir

    if name_changed and location_changed:
        return ("MOVE + RENAME", "🔄")
    elif location_changed:
        return ("MOVE", "📤")
    elif name_changed:
        return ("RENAME", "✏️")
    else:
        return ("NO CHANGE", "➖")


# ============================================================================
# THEME CONFIGURATION
# ============================================================================

# Set appearance mode and default color theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Custom color palette - Deep slate blues with purple accents
COLORS = {
    # Backgrounds
    "bg_darkest": "#0a0a0f",
    "bg_dark": "#0f1117",
    "bg_medium": "#161b22",
    "bg_light": "#1c2128",
    "bg_card": "#21262d",
    "bg_card_hover": "#292e36",

    # Accents
    "accent": "#8b5cf6",
    "accent_hover": "#a78bfa",
    "accent_dim": "#6d28d9",

    # Status colors
    "success": "#10b981",
    "success_hover": "#34d399",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "danger_hover": "#f87171",

    # Text
    "text_primary": "#f0f6fc",
    "text_secondary": "#8b949e",
    "text_dim": "#484f58",

    # Borders
    "border": "#30363d",
    "border_light": "#3d444d",
}


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class FileItem:
    """Represents a file to be organized."""
    path: str
    name: str
    size: str
    file_type: str
    status: str = "pending"  # pending, analyzing, analyzed, approved, rejected, moved, error
    analysis: Optional[AnalysisResult] = None
    thumbnail: Optional[ImageTk.PhotoImage] = None
    error_message: str = ""


# ============================================================================
# FILE CARD WIDGET
# ============================================================================

class FileCard(ctk.CTkFrame):
    """A modern card widget representing a single file."""

    def __init__(
        self,
        parent,
        file_item: FileItem,
        on_approve: Callable,
        on_reject: Callable,
        **kwargs
    ):
        super().__init__(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs
        )

        self.file_item = file_item
        self.on_approve = on_approve
        self.on_reject = on_reject

        self._create_widgets()
        self._bind_hover_effects()

    def _bind_hover_effects(self):
        """Add hover effect to the card."""
        def on_enter(e):
            self.configure(fg_color=COLORS["bg_card_hover"])

        def on_leave(e):
            self.configure(fg_color=self._get_status_color())

        self.bind("<Enter>", on_enter)
        self.bind("<Leave>", on_leave)

    def _get_status_color(self) -> str:
        """Get background color based on status."""
        if self.file_item.status == "approved":
            return "#0d2818"  # Dark green tint
        elif self.file_item.status == "rejected":
            return "#2d1215"  # Dark red tint
        elif self.file_item.status == "moved":
            return "#0d2818"
        return COLORS["bg_card"]

    def _get_file_icon(self) -> str:
        """Get emoji icon based on file type."""
        icons = {
            "image": "🖼️",
            "pdf": "📄",
            "text": "📝",
            "office": "📊",
            "unknown": "📁"
        }
        return icons.get(self.file_item.file_type, "📁")

    def _create_widgets(self):
        """Create all card widgets."""
        # Configure grid
        self.grid_columnconfigure(1, weight=1)

        # === LEFT: File Icon/Thumbnail ===
        icon_frame = ctk.CTkFrame(
            self,
            width=70,
            height=70,
            fg_color=COLORS["bg_medium"],
            corner_radius=10
        )
        icon_frame.grid(row=0, column=0, rowspan=2, padx=16, pady=16, sticky="nw")
        icon_frame.grid_propagate(False)

        # Display thumbnail for images, icon for others
        if self.file_item.file_type == "image":
            try:
                img = Image.open(self.file_item.path)
                img.thumbnail((60, 60), Image.Resampling.LANCZOS)
                self.file_item.thumbnail = ctk.CTkImage(
                    light_image=img,
                    dark_image=img,
                    size=(60, 60)
                )
                thumb_label = ctk.CTkLabel(
                    icon_frame,
                    image=self.file_item.thumbnail,
                    text=""
                )
                thumb_label.place(relx=0.5, rely=0.5, anchor="center")
            except Exception:
                self._show_icon(icon_frame)
        else:
            self._show_icon(icon_frame)

        # === MIDDLE: File Info ===
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.grid(row=0, column=1, sticky="nsew", pady=(16, 8))
        info_frame.grid_columnconfigure(0, weight=1)

        # File name with icon
        name_text = f"{self._get_file_icon()}  {self.file_item.name}"
        self.name_label = ctk.CTkLabel(
            info_frame,
            text=name_text,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text_primary"],
            anchor="w"
        )
        self.name_label.grid(row=0, column=0, sticky="w")

        # File details (size, type)
        details_text = f"{self.file_item.size}  •  {self.file_item.file_type.upper()}"
        self.details_label = ctk.CTkLabel(
            info_frame,
            text=details_text,
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_dim"],
            anchor="w"
        )
        self.details_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        # === Status/Analysis Section ===
        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.grid(row=1, column=1, sticky="nsew", pady=(0, 16))
        self.status_frame.grid_columnconfigure(0, weight=1)

        # Initial status label
        self.status_label = ctk.CTkLabel(
            self.status_frame,
            text="⏳  Waiting for analysis...",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_secondary"],
            anchor="w"
        )
        self.status_label.grid(row=0, column=0, sticky="w")

        # Analysis results (hidden initially)
        self.result_frame = ctk.CTkFrame(self.status_frame, fg_color="transparent")

        self.new_name_label = ctk.CTkLabel(
            self.result_frame,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["success"],
            anchor="w"
        )
        self.new_name_label.grid(row=0, column=0, sticky="w")

        self.category_label = ctk.CTkLabel(
            self.result_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["warning"],
            anchor="w"
        )
        self.category_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self.reasoning_label = ctk.CTkLabel(
            self.result_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_dim"],
            anchor="w",
            wraplength=400,
            justify="left"
        )
        self.reasoning_label.grid(row=2, column=0, sticky="w", pady=(4, 0))

        self.operation_label = ctk.CTkLabel(
            self.result_frame,
            text="",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["accent"],
            anchor="w"
        )
        self.operation_label.grid(row=3, column=0, sticky="w", pady=(4, 0))

        # === RIGHT: Action Buttons ===
        self.action_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_frame.grid(row=0, column=2, rowspan=2, padx=16, pady=16, sticky="e")

        # Status indicator (shown initially)
        self.status_indicator = ctk.CTkLabel(
            self.action_frame,
            text="⏳",
            font=ctk.CTkFont(size=32),
            text_color=COLORS["text_dim"]
        )
        self.status_indicator.pack()

        # Buttons frame (hidden initially)
        self.buttons_frame = ctk.CTkFrame(self.action_frame, fg_color="transparent")

        self.approve_btn = ctk.CTkButton(
            self.buttons_frame,
            text="✓  Approve",
            width=110,
            height=36,
            corner_radius=18,
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self.on_approve(self.file_item)
        )
        self.approve_btn.pack(pady=(0, 8))

        self.reject_btn = ctk.CTkButton(
            self.buttons_frame,
            text="✗  Skip",
            width=110,
            height=36,
            corner_radius=18,
            fg_color="transparent",
            hover_color=COLORS["bg_light"],
            border_width=2,
            border_color=COLORS["danger"],
            text_color=COLORS["danger"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self.on_reject(self.file_item)
        )
        self.reject_btn.pack()

    def _show_icon(self, parent):
        """Show file type icon."""
        icon_colors = {
            "image": "#a78bfa",
            "pdf": "#f87171",
            "text": "#60a5fa",
            "office": "#34d399",
            "unknown": COLORS["text_dim"]
        }
        color = icon_colors.get(self.file_item.file_type, COLORS["text_dim"])

        icon_label = ctk.CTkLabel(
            parent,
            text=self._get_file_icon(),
            font=ctk.CTkFont(size=28),
            text_color=color
        )
        icon_label.place(relx=0.5, rely=0.5, anchor="center")

    def update_status(self, status: str, message: str = ""):
        """Update the card's visual status."""
        self.file_item.status = status
        self.configure(fg_color=self._get_status_color())

        if status == "analyzing":
            self.status_label.configure(
                text="🔍  Analyzing with Claude AI...",
                text_color=COLORS["warning"]
            )
            self.status_indicator.configure(text="🔄", text_color=COLORS["warning"])

        elif status == "analyzed":
            # Hide status label, show results
            self.status_label.grid_forget()
            self.result_frame.grid(row=0, column=0, sticky="w")

            analysis = self.file_item.analysis

            # Get category emoji and operation type
            category_emoji = get_category_emoji(analysis.category)

            # Calculate target path for operation type
            target_dir = Path(self.file_item.path).parent / analysis.category
            target_path = str(target_dir / analysis.new_name)
            operation_label, operation_emoji = get_operation_type(
                self.file_item.path,
                target_path,
                self.file_item.name,
                analysis.new_name
            )

            self.new_name_label.configure(text=f"📝  New name: {analysis.new_name}")
            self.category_label.configure(text=f"{category_emoji}  Category: {analysis.category}")
            self.reasoning_label.configure(text=f'💭 "{analysis.reasoning}"')
            self.operation_label.configure(text=f"{operation_emoji}  Operation: {operation_label}")

            # Show action buttons
            self.status_indicator.pack_forget()
            self.buttons_frame.pack()

        elif status == "approved":
            self.buttons_frame.pack_forget()
            self.status_indicator.configure(text="✅", text_color=COLORS["success"])
            self.status_indicator.pack()

        elif status == "rejected":
            self.buttons_frame.pack_forget()
            self.status_indicator.configure(text="⏭️", text_color=COLORS["text_dim"])
            self.status_indicator.pack()

        elif status == "moved":
            self.status_indicator.configure(text="🎉", text_color=COLORS["success"])

        elif status == "error":
            self.status_label.configure(
                text=f"❌  {message}",
                text_color=COLORS["danger"]
            )
            self.status_indicator.configure(text="⚠️", text_color=COLORS["danger"])


# ============================================================================
# MAIN APPLICATION
# ============================================================================

class DesktopJanitorApp(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        # Window configuration
        self.title("🧹 Desktop Janitor")
        self.geometry("1050x800")
        self.minsize(950, 700)
        self.configure(fg_color=COLORS["bg_darkest"])

        # Center window on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth() - 1050) // 2
        y = (self.winfo_screenheight() - 800) // 2
        self.geometry(f"+{x}+{y}")

        # State
        self.files: List[FileItem] = []
        self.cards: List[FileCard] = []
        self.target_dir = ""
        self.output_dir = ""
        self.is_analyzing = False

        # Build UI
        self._create_header()
        self._create_control_bar()
        self._create_action_bar()
        self._create_file_list()
        self._create_footer()

    def _create_header(self):
        """Create the header section."""
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=32, pady=(24, 16))

        # Logo and title container
        title_container = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_container.pack(side="left")

        # App icon
        icon_label = ctk.CTkLabel(
            title_container,
            text="🧹",
            font=ctk.CTkFont(size=42)
        )
        icon_label.pack(side="left", padx=(0, 16))

        # Title and subtitle
        text_container = ctk.CTkFrame(title_container, fg_color="transparent")
        text_container.pack(side="left")

        title_label = ctk.CTkLabel(
            text_container,
            text="Desktop Janitor",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLORS["text_primary"]
        )
        title_label.pack(anchor="w")

        subtitle_label = ctk.CTkLabel(
            text_container,
            text="AI-Powered File Organization  •  Powered by Claude",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_secondary"]
        )
        subtitle_label.pack(anchor="w")

    def _create_control_bar(self):
        """Create the folder selection control bar."""
        control_frame = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_medium"],
            corner_radius=12
        )
        control_frame.pack(fill="x", padx=32, pady=(0, 16))

        inner_frame = ctk.CTkFrame(control_frame, fg_color="transparent")
        inner_frame.pack(fill="x", padx=20, pady=16)

        # Folder icon
        folder_icon = ctk.CTkLabel(
            inner_frame,
            text="📁",
            font=ctk.CTkFont(size=20)
        )
        folder_icon.pack(side="left", padx=(0, 12))

        # Folder entry
        self.folder_entry = ctk.CTkEntry(
            inner_frame,
            placeholder_text="Select a folder to organize...",
            height=44,
            corner_radius=10,
            border_width=2,
            border_color=COLORS["border"],
            fg_color=COLORS["bg_dark"],
            font=ctk.CTkFont(size=13)
        )
        self.folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 12))

        # Browse button
        browse_btn = ctk.CTkButton(
            inner_frame,
            text="Browse",
            width=100,
            height=44,
            corner_radius=10,
            fg_color=COLORS["bg_light"],
            hover_color=COLORS["bg_card"],
            border_width=1,
            border_color=COLORS["border"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._browse_folder
        )
        browse_btn.pack(side="left", padx=(0, 8))

        # Scan button
        scan_btn = ctk.CTkButton(
            inner_frame,
            text="🔍  Scan",
            width=110,
            height=44,
            corner_radius=10,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._scan_folder
        )
        scan_btn.pack(side="left")

    def _create_action_bar(self):
        """Create the action buttons bar."""
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(fill="x", padx=32, pady=(0, 12))

        # Left side: Status text
        self.status_label = ctk.CTkLabel(
            action_frame,
            text="📂  Select a folder to get started",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_secondary"]
        )
        self.status_label.pack(side="left")

        # Right side: Action buttons
        buttons_frame = ctk.CTkFrame(action_frame, fg_color="transparent")
        buttons_frame.pack(side="right")

        # Analyze All button
        self.analyze_btn = ctk.CTkButton(
            buttons_frame,
            text="🤖  Analyze All",
            width=140,
            height=40,
            corner_radius=20,
            fg_color=COLORS["warning"],
            hover_color="#fbbf24",
            text_color=COLORS["bg_darkest"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._analyze_all
        )
        self.analyze_btn.pack(side="left", padx=(0, 8))

        # Approve All button
        self.approve_all_btn = ctk.CTkButton(
            buttons_frame,
            text="✓  Approve All",
            width=130,
            height=40,
            corner_radius=20,
            fg_color=COLORS["success"],
            hover_color=COLORS["success_hover"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._approve_all
        )
        self.approve_all_btn.pack(side="left", padx=(0, 8))

        # Skip All button
        self.reject_all_btn = ctk.CTkButton(
            buttons_frame,
            text="✗  Skip All",
            width=110,
            height=40,
            corner_radius=20,
            fg_color="transparent",
            hover_color=COLORS["bg_light"],
            border_width=2,
            border_color=COLORS["border"],
            text_color=COLORS["text_secondary"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._reject_all
        )
        self.reject_all_btn.pack(side="left", padx=(0, 8))

        # Move Files button
        self.execute_btn = ctk.CTkButton(
            buttons_frame,
            text="🚀  Move Files",
            width=130,
            height=40,
            corner_radius=20,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._execute_moves
        )
        self.execute_btn.pack(side="left")

    def _create_file_list(self):
        """Create the scrollable file list area."""
        # Container frame
        self.list_container = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_medium"],
            corner_radius=12
        )
        self.list_container.pack(fill="both", expand=True, padx=32, pady=(0, 12))

        # Progress bar (hidden initially)
        self.progress_frame = ctk.CTkFrame(self.list_container, fg_color="transparent")

        self.progress_label = ctk.CTkLabel(
            self.progress_frame,
            text="Analyzing files...",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_secondary"]
        )
        self.progress_label.pack(pady=(0, 8))

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame,
            width=400,
            height=8,
            corner_radius=4,
            fg_color=COLORS["bg_dark"],
            progress_color=COLORS["accent"]
        )
        self.progress_bar.pack()
        self.progress_bar.set(0)

        # Empty state
        self.empty_frame = ctk.CTkFrame(self.list_container, fg_color="transparent")
        self.empty_frame.pack(fill="both", expand=True)

        empty_icon = ctk.CTkLabel(
            self.empty_frame,
            text="📂",
            font=ctk.CTkFont(size=64)
        )
        empty_icon.pack(pady=(100, 16))

        empty_title = ctk.CTkLabel(
            self.empty_frame,
            text="No files loaded",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text_secondary"]
        )
        empty_title.pack()

        empty_desc = ctk.CTkLabel(
            self.empty_frame,
            text="Select a folder and click Scan to find files to organize",
            font=ctk.CTkFont(size=13),
            text_color=COLORS["text_dim"]
        )
        empty_desc.pack(pady=(4, 0))

        # Supported formats hint
        formats_label = ctk.CTkLabel(
            self.empty_frame,
            text="Supports: Images, PDFs, Text files, Word, Excel, PowerPoint",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_dim"]
        )
        formats_label.pack(pady=(16, 0))

        # Scrollable file list (hidden initially)
        self.scroll_frame = ctk.CTkScrollableFrame(
            self.list_container,
            fg_color="transparent",
            corner_radius=0
        )

    def _create_footer(self):
        """Create the footer/stats bar."""
        footer_frame = ctk.CTkFrame(
            self,
            height=50,
            fg_color=COLORS["bg_medium"],
            corner_radius=0
        )
        footer_frame.pack(fill="x", side="bottom")
        footer_frame.pack_propagate(False)

        self.stats_label = ctk.CTkLabel(
            footer_frame,
            text="Ready to organize your files  •  Desktop Janitor v1.0",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_dim"]
        )
        self.stats_label.pack(expand=True)

    # ========================================================================
    # EVENT HANDLERS
    # ========================================================================

    def _browse_folder(self):
        """Open folder browser dialog."""
        folder = ctk.filedialog.askdirectory(title="Select folder to organize")
        if folder:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, folder)

    def _scan_folder(self):
        """Scan the selected folder for supported files."""
        folder = self.folder_entry.get().strip()

        if not folder:
            self._show_message("No Folder Selected", "Please select a folder to scan.", "warning")
            return

        if not os.path.isdir(folder):
            self._show_message("Invalid Folder", "The selected path is not a valid folder.", "error")
            return

        self.target_dir = folder
        self.output_dir = folder

        # Clear existing
        self.files.clear()
        self.cards.clear()

        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        # Scan for files
        try:
            file_list = scan_directory(folder, recursive=False)
        except Exception as e:
            self._show_message("Scan Error", f"Failed to scan folder: {e}", "error")
            return

        if not file_list:
            self.empty_frame.pack(fill="both", expand=True)
            self.scroll_frame.pack_forget()
            self.status_label.configure(text="⚠️  No supported files found in this folder")
            return

        # Show file list, hide empty state
        self.empty_frame.pack_forget()
        self.scroll_frame.pack(fill="both", expand=True, padx=8, pady=8)

        # Create file cards
        for file_path, file_name, file_size in file_list:
            file_type = get_file_type(file_path)
            file_item = FileItem(
                path=file_path,
                name=file_name,
                size=file_size,
                file_type=file_type
            )
            self.files.append(file_item)

            card = FileCard(
                self.scroll_frame,
                file_item,
                on_approve=self._approve_file,
                on_reject=self._reject_file
            )
            card.pack(fill="x", pady=4, padx=4)
            self.cards.append(card)

        self.status_label.configure(
            text=f"📊  Found {len(self.files)} files  •  Click 'Analyze All' to start"
        )
        self._update_stats()

    def _analyze_all(self):
        """Analyze all pending files with Claude."""
        if not ANTHROPIC_API_KEY:
            self._show_message(
                "API Key Missing",
                "Please set the ANTHROPIC_API_KEY environment variable.\n\n"
                "Windows (PowerShell):\n$env:ANTHROPIC_API_KEY='your-key'\n\n"
                "Then restart the application.",
                "error"
            )
            return

        if self.is_analyzing:
            return

        pending = [f for f in self.files if f.status == "pending"]
        if not pending:
            self._show_message("Nothing to Analyze", "No pending files to analyze.", "info")
            return

        self.is_analyzing = True
        self.analyze_btn.configure(state="disabled")

        # Show progress bar
        self.progress_frame.pack(pady=16)
        self.progress_bar.set(0)

        # Start analysis thread
        thread = threading.Thread(target=self._analyze_thread, args=(pending,))
        thread.daemon = True
        thread.start()

    def _analyze_thread(self, files: List[FileItem]):
        """Background thread for file analysis."""
        total = len(files)

        for i, file_item in enumerate(files):
            if file_item.status != "pending":
                continue

            # Update UI
            card = self._get_card(file_item)
            if card:
                self.after(0, lambda c=card: c.update_status("analyzing"))

            # Update progress
            progress = (i + 1) / total
            self.after(0, lambda p=progress, idx=i+1, t=total: self._update_progress(p, idx, t))

            # Analyze with Claude
            result = analyze_file(file_item.path, file_item.name)
            file_item.analysis = result

            if result.success:
                file_item.status = "analyzed"
                if card:
                    self.after(0, lambda c=card: c.update_status("analyzed"))
            else:
                file_item.status = "error"
                file_item.error_message = result.error
                if card:
                    self.after(0, lambda c=card, e=result.error: c.update_status("error", e))

            self.after(0, self._update_stats)

        # Complete
        self.is_analyzing = False
        self.after(0, self._analysis_complete)

    def _update_progress(self, progress: float, current: int, total: int):
        """Update the progress bar and label."""
        self.progress_bar.set(progress)
        self.progress_label.configure(text=f"🔍  Analyzing file {current} of {total}...")

    def _analysis_complete(self):
        """Called when analysis is complete."""
        self.analyze_btn.configure(state="normal")
        self.progress_frame.pack_forget()
        self.status_label.configure(
            text="✅  Analysis complete  •  Review and approve files to move"
        )

    def _get_card(self, file_item: FileItem) -> Optional[FileCard]:
        """Get the card widget for a file item."""
        for card in self.cards:
            if card.file_item == file_item:
                return card
        return None

    def _approve_file(self, file_item: FileItem):
        """Approve a single file."""
        file_item.status = "approved"
        card = self._get_card(file_item)
        if card:
            card.update_status("approved")
        self._update_stats()

    def _reject_file(self, file_item: FileItem):
        """Reject/skip a single file."""
        file_item.status = "rejected"
        card = self._get_card(file_item)
        if card:
            card.update_status("rejected")
        self._update_stats()

    def _approve_all(self):
        """Approve all analyzed files."""
        for f in self.files:
            if f.status == "analyzed":
                self._approve_file(f)

    def _reject_all(self):
        """Reject all analyzed files."""
        for f in self.files:
            if f.status == "analyzed":
                self._reject_file(f)

    def _execute_moves(self):
        """Move all approved files to their new locations."""
        approved = [f for f in self.files if f.status == "approved"]

        if not approved:
            self._show_message("Nothing to Move", "No approved files to move.", "info")
            return

        # Confirm
        dialog = ctk.CTkInputDialog(
            text=f"Move {len(approved)} files to their new locations?\n\nType 'yes' to confirm:",
            title="Confirm Move"
        )
        response = dialog.get_input()

        if response != "yes":
            return

        moved = 0
        errors = 0

        for file_item in approved:
            if not file_item.analysis:
                continue

            dest_dir = Path(self.output_dir) / file_item.analysis.category
            dest_dir.mkdir(parents=True, exist_ok=True)

            dest_path = dest_dir / file_item.analysis.new_name

            # Handle conflicts
            if dest_path.exists():
                base, ext = dest_path.stem, dest_path.suffix
                counter = 1
                while dest_path.exists():
                    dest_path = dest_dir / f"{base}_{counter}{ext}"
                    counter += 1

            try:
                shutil.move(file_item.path, str(dest_path))
                file_item.status = "moved"
                moved += 1
                card = self._get_card(file_item)
                if card:
                    card.update_status("moved")
            except Exception as e:
                file_item.status = "error"
                errors += 1
                card = self._get_card(file_item)
                if card:
                    card.update_status("error", str(e))

        self._update_stats()
        self._generate_report(moved, errors)

        self._show_message(
            "Complete! 🎉",
            f"Successfully moved {moved} files!\nErrors: {errors}",
            "info"
        )

    def _update_stats(self):
        """Update the footer stats."""
        if not self.files:
            self.stats_label.configure(text="Ready to organize your files  •  Desktop Janitor v1.0")
            return

        pending = sum(1 for f in self.files if f.status == "pending")
        analyzed = sum(1 for f in self.files if f.status == "analyzed")
        approved = sum(1 for f in self.files if f.status == "approved")
        moved = sum(1 for f in self.files if f.status == "moved")

        parts = []
        if pending:
            parts.append(f"⏳ {pending} pending")
        if analyzed:
            parts.append(f"🔍 {analyzed} analyzed")
        if approved:
            parts.append(f"✅ {approved} approved")
        if moved:
            parts.append(f"📦 {moved} moved")

        self.stats_label.configure(text="  •  ".join(parts) if parts else "Ready")

    def _generate_report(self, moved: int, errors: int):
        """Generate a session report."""
        report = [
            "# 🧹 Desktop Janitor Report\n",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**Source:** {self.target_dir}\n",
            "## Summary\n",
            f"- ✅ Files Moved: {moved}",
            f"- ❌ Errors: {errors}\n",
            "## Files Organized\n",
            "| Original | New Name | Category |",
            "|----------|----------|----------|"
        ]

        for f in self.files:
            if f.status == "moved" and f.analysis:
                report.append(f"| {f.name} | {f.analysis.new_name} | {f.analysis.category} |")

        report.append("\n---")
        report.append("*Generated by Desktop Janitor - AI-Powered File Organization*")

        try:
            report_path = Path(self.output_dir) / "JANITOR_REPORT.md"
            with open(report_path, "w", encoding="utf-8") as f:
                f.write("\n".join(report))
        except Exception:
            pass

    def _show_message(self, title: str, message: str, msg_type: str = "info"):
        """Show a message dialog."""
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("400x200")
        dialog.transient(self)
        dialog.grab_set()

        # Center dialog
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 400) // 2
        y = self.winfo_y() + (self.winfo_height() - 200) // 2
        dialog.geometry(f"+{x}+{y}")

        # Icon based on type
        icons = {"info": "ℹ️", "warning": "⚠️", "error": "❌"}
        icon = icons.get(msg_type, "ℹ️")

        icon_label = ctk.CTkLabel(
            dialog,
            text=icon,
            font=ctk.CTkFont(size=36)
        )
        icon_label.pack(pady=(20, 10))

        msg_label = ctk.CTkLabel(
            dialog,
            text=message,
            font=ctk.CTkFont(size=13),
            wraplength=350
        )
        msg_label.pack(pady=(0, 20))

        ok_btn = ctk.CTkButton(
            dialog,
            text="OK",
            width=100,
            height=36,
            corner_radius=18,
            command=dialog.destroy
        )
        ok_btn.pack()


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Launch the Desktop Janitor GUI."""
    if not ANTHROPIC_API_KEY:
        print("⚠️  Warning: ANTHROPIC_API_KEY not set.")
        print("   Set it before analyzing files:")
        print("   Windows (PowerShell): $env:ANTHROPIC_API_KEY='your-key'")
        print("   Windows (CMD): set ANTHROPIC_API_KEY=your-key")
        print()

    app = DesktopJanitorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
