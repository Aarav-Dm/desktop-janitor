#!/usr/bin/env python3
"""
Desktop Janitor - AI-Powered File Organizer

Uses Claude's vision and text analysis to intelligently organize messy folders.
"""

import argparse
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.table import Table
    from rich.prompt import Confirm
    from rich import print as rprint
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from config import SUPPORTED_EXTENSIONS
from file_handlers import scan_directory, get_file_type
from analyzer import analyze_file, AnalysisResult


# Initialize console
console = Console() if RICH_AVAILABLE else None


class OrganizationStats:
    """Track statistics for the organization session."""

    def __init__(self):
        self.files_scanned = 0
        self.files_organized = 0
        self.files_skipped = 0
        self.files_failed = 0
        self.trash_candidates = 0
        self.categories_used = {}
        self.actions = []  # List of (original, new_path, reasoning)

    def add_action(self, original: str, new_path: str, category: str, reasoning: str):
        self.actions.append({
            "original": original,
            "new_path": new_path,
            "category": category,
            "reasoning": reasoning,
            "timestamp": datetime.now().isoformat()
        })
        self.files_organized += 1
        self.categories_used[category] = self.categories_used.get(category, 0) + 1

        if "_Trash_Candidate" in category:
            self.trash_candidates += 1


def print_banner():
    """Print the application banner."""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║     🧹 DESKTOP JANITOR - AI-Powered File Organizer 🧹     ║
    ║                                                           ║
    ║         Powered by Claude Vision & Intelligence           ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    if RICH_AVAILABLE:
        console.print(Panel(banner, style="bold blue"))
    else:
        print(banner)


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


def get_operation_type(original_path: str, target_path: str, original_name: str, new_name: str) -> str:
    """Determine if operation is Rename, Move, or Both."""
    original_dir = str(Path(original_path).parent)
    target_dir = str(Path(target_path).parent)

    name_changed = original_name != new_name
    location_changed = original_dir != target_dir

    if name_changed and location_changed:
        return "MOVE + RENAME"
    elif location_changed:
        return "MOVE"
    elif name_changed:
        return "RENAME"
    else:
        return "NO CHANGE"


def print_file_info(filename: str, size: str, file_type: str):
    """Print information about the current file."""
    if RICH_AVAILABLE:
        console.print(f"\n[bold cyan]📄 File:[/] {filename}")
        console.print(f"   [dim]Size: {size} | Type: {file_type}[/]")
    else:
        print(f"\n📄 File: {filename}")
        print(f"   Size: {size} | Type: {file_type}")


def print_analysis(result: AnalysisResult, target_path: str, original_path: str, original_name: str):
    """Print the analysis result with enhanced formatting."""
    category_emoji = get_category_emoji(result.category)
    operation_type = get_operation_type(original_path, target_path, original_name, result.new_name)

    # Choose color for operation label
    if "MOVE + RENAME" in operation_type:
        op_color = "magenta"
        op_emoji = "🔄"
    elif "MOVE" in operation_type:
        op_color = "blue"
        op_emoji = "📤"
    elif "RENAME" in operation_type:
        op_color = "yellow"
        op_emoji = "✏️"
    else:
        op_color = "dim"
        op_emoji = "➖"

    if RICH_AVAILABLE:
        console.print(f"   [bold green]✨ Analysis:[/] {result.reasoning}")
        console.print(f"   [bold cyan]{category_emoji}  Category:[/] {result.category}")
        console.print(f"   [bold yellow]📝 New name:[/] {result.new_name}")
        console.print(f"   [bold blue]📍 Target location:[/] {target_path}")
        console.print(f"   [bold {op_color}]{op_emoji}  Operation:[/] [{op_color}]{operation_type}[/{op_color}]")
    else:
        print(f"   ✨ Analysis: {result.reasoning}")
        print(f"   {category_emoji}  Category: {result.category}")
        print(f"   📝 New name: {result.new_name}")
        print(f"   📍 Target location: {target_path}")
        print(f"   {op_emoji}  Operation: {operation_type}")


def print_error(message: str):
    """Print an error message."""
    if RICH_AVAILABLE:
        console.print(f"   [bold red]❌ Error:[/] {message}")
    else:
        print(f"   ❌ Error: {message}")


def print_skip(reason: str):
    """Print a skip message."""
    if RICH_AVAILABLE:
        console.print(f"   [dim]⏭️  Skipped: {reason}[/]")
    else:
        print(f"   ⏭️  Skipped: {reason}")


def confirm_action(dry_run: bool, auto_yes: bool) -> bool:
    """Ask user to confirm the action."""
    if dry_run:
        if RICH_AVAILABLE:
            console.print("   [dim italic](Dry run - no changes made)[/]")
        else:
            print("   (Dry run - no changes made)")
        return False

    if auto_yes:
        return True

    if RICH_AVAILABLE:
        return Confirm.ask("   Proceed with this change?", default=False)
    else:
        response = input("   Proceed with this change? [y/N]: ").strip().lower()
        return response in ("y", "yes")


def move_file(source: str, dest_dir: str, new_name: str) -> Tuple[bool, str]:
    """
    Move and rename a file.

    Returns:
        Tuple of (success, destination_path or error_message)
    """
    try:
        # Create destination directory if it doesn't exist
        dest_path = Path(dest_dir)
        dest_path.mkdir(parents=True, exist_ok=True)

        # Full destination path
        destination = dest_path / new_name

        # Handle name conflicts
        if destination.exists():
            base = destination.stem
            ext = destination.suffix
            counter = 1
            while destination.exists():
                destination = dest_path / f"{base}_{counter}{ext}"
                counter += 1

        # Move the file
        shutil.move(source, str(destination))
        return True, str(destination)

    except Exception as e:
        return False, str(e)


def generate_report(stats: OrganizationStats, output_dir: str, dry_run: bool) -> str:
    """Generate a markdown report of the organization session."""
    report_lines = [
        "# 🧹 Desktop Janitor Report",
        "",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Mode:** {'Dry Run (no changes made)' if dry_run else 'Live'}",
        "",
        "## 📊 Summary",
        "",
        f"- **Files Scanned:** {stats.files_scanned}",
        f"- **Files Organized:** {stats.files_organized}",
        f"- **Files Skipped:** {stats.files_skipped}",
        f"- **Files Failed:** {stats.files_failed}",
        f"- **Trash Candidates Found:** {stats.trash_candidates}",
        "",
    ]

    if stats.categories_used:
        report_lines.extend([
            "## 📁 Categories Used",
            "",
        ])
        for category, count in sorted(stats.categories_used.items(), key=lambda x: -x[1]):
            report_lines.append(f"- **{category}:** {count} files")
        report_lines.append("")

    if stats.actions:
        report_lines.extend([
            "## 📋 Actions Taken",
            "",
            "| Original File | New Location | Reasoning |",
            "|--------------|--------------|-----------|",
        ])
        for action in stats.actions:
            orig = Path(action["original"]).name
            new = action["new_path"]
            reason = action["reasoning"][:50] + "..." if len(action["reasoning"]) > 50 else action["reasoning"]
            report_lines.append(f"| {orig} | {new} | {reason} |")
        report_lines.append("")

    # Fun summary
    if stats.files_organized > 0:
        report_lines.extend([
            "## 🎉 Achievement Unlocked!",
            "",
            f"You just organized **{stats.files_organized}** files like a pro!",
            "",
        ])

        if stats.trash_candidates > 0:
            report_lines.append(f"🗑️ Found **{stats.trash_candidates}** files that might be garbage. Check the `_Trash_Candidate` folder!")

    report_lines.extend([
        "",
        "---",
        "*Generated by Desktop Janitor - AI-Powered File Organization*",
        "",
        "🤖 Powered by Claude"
    ])

    return "\n".join(report_lines)


def run_janitor(
    target_dir: str,
    output_dir: str = None,
    dry_run: bool = True,
    auto_yes: bool = False,
    recursive: bool = False,
    generate_readme: bool = True
):
    """
    Main function to run the Desktop Janitor.

    Args:
        target_dir: Directory to scan for files
        output_dir: Directory to organize files into (default: same as target)
        dry_run: If True, only show what would be done without making changes
        auto_yes: If True, don't ask for confirmation
        recursive: If True, scan subdirectories
        generate_readme: If True, generate a README report after completion
    """
    print_banner()

    # Validate directories
    target_path = Path(target_dir).resolve()
    if not target_path.exists():
        print_error(f"Target directory not found: {target_dir}")
        sys.exit(1)

    output_path = Path(output_dir).resolve() if output_dir else target_path
    output_path.mkdir(parents=True, exist_ok=True)

    if RICH_AVAILABLE:
        console.print(f"\n[bold]Target folder:[/] {target_path}")
        console.print(f"[bold]Output folder:[/] {output_path}")
        console.print(f"[bold]Mode:[/] {'🔍 Dry Run' if dry_run else '⚡ Live'}")
        console.print(f"[bold]Recursive:[/] {'Yes' if recursive else 'No'}")
    else:
        print(f"\nTarget folder: {target_path}")
        print(f"Output folder: {output_path}")
        print(f"Mode: {'🔍 Dry Run' if dry_run else '⚡ Live'}")
        print(f"Recursive: {'Yes' if recursive else 'No'}")

    # Scan directory
    try:
        files = scan_directory(str(target_path), recursive=recursive)
    except Exception as e:
        print_error(f"Failed to scan directory: {e}")
        sys.exit(1)

    if not files:
        if RICH_AVAILABLE:
            console.print("\n[yellow]No supported files found in the target directory.[/]")
        else:
            print("\nNo supported files found in the target directory.")
        print(f"Supported extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        return

    if RICH_AVAILABLE:
        console.print(f"\n[bold green]Found {len(files)} files to analyze[/]\n")
    else:
        print(f"\nFound {len(files)} files to analyze\n")

    # Initialize stats
    stats = OrganizationStats()
    stats.files_scanned = len(files)

    # Process each file
    for file_path, filename, file_size in files:
        file_type = get_file_type(file_path)
        print_file_info(filename, file_size, file_type)

        # Analyze with Claude
        if RICH_AVAILABLE:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True
            ) as progress:
                progress.add_task("Analyzing with Claude...", total=None)
                result = analyze_file(file_path, filename)
        else:
            print("   Analyzing with Claude...")
            result = analyze_file(file_path, filename)

        if not result.success:
            print_error(result.error)
            stats.files_failed += 1
            continue

        # Calculate target path
        target_file_path = output_path / result.category / result.new_name
        print_analysis(result, str(target_file_path), file_path, filename)

        # Confirm and execute
        if confirm_action(dry_run, auto_yes):
            success, result_path = move_file(
                file_path,
                str(output_path / result.category),
                result.new_name
            )

            if success:
                if RICH_AVAILABLE:
                    console.print(f"   [bold green]✅ Moved successfully![/]")
                else:
                    print("   ✅ Moved successfully!")
                stats.add_action(file_path, result_path, result.category, result.reasoning)
            else:
                print_error(f"Failed to move: {result_path}")
                stats.files_failed += 1
        else:
            if not dry_run:
                stats.files_skipped += 1

    # Print summary
    if RICH_AVAILABLE:
        summary_table = Table(title="\n📊 Session Summary")
        summary_table.add_column("Metric", style="cyan")
        summary_table.add_column("Value", style="green")
        summary_table.add_row("Files Scanned", str(stats.files_scanned))
        summary_table.add_row("Files Organized", str(stats.files_organized))
        summary_table.add_row("Files Skipped", str(stats.files_skipped))
        summary_table.add_row("Files Failed", str(stats.files_failed))
        summary_table.add_row("Trash Candidates", str(stats.trash_candidates))
        console.print(summary_table)
    else:
        print("\n" + "="*50)
        print("📊 Session Summary")
        print("="*50)
        print(f"Files Scanned: {stats.files_scanned}")
        print(f"Files Organized: {stats.files_organized}")
        print(f"Files Skipped: {stats.files_skipped}")
        print(f"Files Failed: {stats.files_failed}")
        print(f"Trash Candidates: {stats.trash_candidates}")

    # Generate report
    if generate_readme and (stats.files_organized > 0 or dry_run):
        report = generate_report(stats, str(output_path), dry_run)
        report_path = output_path / "JANITOR_REPORT.md"

        if not dry_run:
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(report)
            if RICH_AVAILABLE:
                console.print(f"\n[bold blue]📝 Report saved to:[/] {report_path}")
            else:
                print(f"\n📝 Report saved to: {report_path}")
        else:
            if RICH_AVAILABLE:
                console.print(f"\n[dim](Dry run - report would be saved to: {report_path})[/]")
            else:
                print(f"\n(Dry run - report would be saved to: {report_path})")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="🧹 Desktop Janitor - AI-Powered File Organizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s ~/Downloads                    Dry run on Downloads folder
  %(prog)s ~/Downloads --live             Actually move files (with confirmation)
  %(prog)s ~/Downloads --live --yes       Move files without confirmation
  %(prog)s ~/Desktop -o ~/Organized       Organize Desktop into separate folder
  %(prog)s ~/Downloads -r                 Include subdirectories

Environment:
  ANTHROPIC_API_KEY    Your Anthropic API key (required)
        """
    )

    parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Directory to scan and organize (not required with --gui)"
    )

    parser.add_argument(
        "-o", "--output",
        help="Output directory for organized files (default: same as target)"
    )

    parser.add_argument(
        "--live",
        action="store_true",
        help="Actually move files (default is dry-run mode)"
    )

    parser.add_argument(
        "-y", "--yes",
        action="store_true",
        help="Auto-confirm all actions (use with --live)"
    )

    parser.add_argument(
        "-r", "--recursive",
        action="store_true",
        help="Scan subdirectories recursively"
    )

    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Don't generate the summary report"
    )

    parser.add_argument(
        "--gui",
        action="store_true",
        help="Launch the graphical user interface"
    )

    args = parser.parse_args()

    # Launch GUI if requested
    if args.gui:
        try:
            from gui import main as gui_main
            gui_main()
            return
        except ImportError as e:
            print(f"❌ Error: GUI dependencies not installed: {e}")
            print("\nInstall with: pip install Pillow")
            sys.exit(1)

    # Require target for CLI mode
    if not args.target:
        print("❌ Error: Please specify a target directory")
        print("\nUsage: python janitor.py <folder> [options]")
        print("       python janitor.py --gui")
        sys.exit(1)

    # Check for API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ Error: ANTHROPIC_API_KEY environment variable not set")
        print("\nTo set it:")
        print("  export ANTHROPIC_API_KEY='your-api-key-here'")
        print("\nGet your API key at: https://console.anthropic.com/")
        sys.exit(1)

    # Run the janitor
    run_janitor(
        target_dir=args.target,
        output_dir=args.output,
        dry_run=not args.live,
        auto_yes=args.yes,
        recursive=args.recursive,
        generate_readme=not args.no_report
    )


if __name__ == "__main__":
    main()
