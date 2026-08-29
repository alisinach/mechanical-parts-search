#!/usr/bin/env python3
"""
محیط کاربری خط فرمان (Console UI) برای موتور جستجوی قطعات mecani
Mechanical Parts Search Engine - Console User Interface

ویژگی‌ها:
- انتخاب فایل فرم (فایل محصولات فارسی/انگلیسی)
- انتخاب فایل تمام محصولات (فایل referans/索引)
- اجرای موتور جستجو با پیشرفت نشان داده شده
- نمایش نتایج با امتیازدهی و فیلترهای قابل تنظیم
- قابلیت ذخیره تنظیمات برای استفاده مجدد

Features:
- Select form Excel file (product descriptions)
- Select reference/index Excel file
- Run search engine with progress display
- Show results with scoring and filterable thresholds
- Save settings for quick reuse
"""

import sys
import os
import argparse
import json
import time
import threading
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.utils import get_column_letter
    OPENPYXL_WRITE_AVAILABLE = True
except ImportError:
    OPENPYXL_WRITE_AVAILABLE = False

# Add project directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import openpyxl
    from openpyxl.utils import get_column_letter
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

from product_search_engine import (
    normalize, extract_dimensions, detect_part_type,
    final_score, text_similarity, build_index, SearchIndex,
    DEFAULT_THRESHOLD, DEFAULT_TOP_N, DEFAULT_SCORER,
    FILL_GOOD, FILL_HEAD
)


def ensure_openpyxl():
    """Verify openpyxl is available, install if needed."""
    if not OPENPYXL_AVAILABLE:
        import subprocess
        print("Installing openpyxl...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "openpyxl"])
        globals()['OPENPYXL_AVAILABLE'] = True


def print_slow(text, delay=0.01):
    """Print text character by character for visual effect."""
    for char in text:
        sys.stdout.print(char)
        sys.stdout.flush()
        time.sleep(delay)
    print()


# ─────────────────────────── بنر و انیمیشن ───────────────────────────

BANNER_TITLE = "WAREHOUSE MECHANICAL PRODUCT MATCHER ENGINE"
BANNER_CREDIT = "by Alisinach.ir summer 2026"

COLORS_ENABLED = False
ACCENT = "38;5;209"      # تراکوتای گرم — یک رنگ واحد و زیبا برای همه بنر
ACCENT_DIM = "38;5;180"  # توناژ ملایمتر برای حاشیه
BANNER_WIDTH = 60
ANIM_DELAY = 0.12        # ثانیه بین فریمهای انیمیشن (سریع‌تر برای حرکت X همزمان)

# حرکت افقی گربه
CAT_X_MIN = 0
CAT_X_MAX = 30           # حداکثر جابجایی افقی (کاراکتر)
CAT_X_STEP = 1           # گام هر فریم


def init_colors():
    """فعالسازی رنگهای ANSI اگر ترمینال پشتیبانی کند."""
    global COLORS_ENABLED
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return
    if os.name == "nt":
        os.system("")  # فعالسازی VT escape در ویندوز ۱۰+
    COLORS_ENABLED = True


def _c(text, code=None):
    """رنگ کردن یک متن (اگر رنگ فعال باشد)."""
    if not COLORS_ENABLED or code is None:
        return text
    return f"\x1b[{code}m{text}\x1b[0m"


# فریمهای انیمیشن گربه رقضنده — مینیمال و تمیز (هر فریم ۵ خط)
_CAT_FRAMES = [
    [  # دستها بالا
        "      ♪       ♫      ",
        "        /\\_/\\        ",
        "       ( ^.^ )       ",
        "       /> ^ <\\       ",
        "       \"     \"       ",
    ],
    [  # دستها باز
        "         ♫           ",
        "        /\\_/\\        ",
        "   ──  ( ^.^ )  ──   ",
        "        > ^ <        ",
        "        |   |        ",
    ],
    [  # دستها پایین
        "      ♫       ♪      ",
        "        /\\_/\\        ",
        "       ( ^.^ )       ",
        "       \\> ^ </       ",
        "        |   |        ",
    ],
    [  # پرش!
        "    ♪   ♫   ♪        ",
        "        /\\_/\\        ",
        "       ( ^.^ )       ",
        "        > ^ <        ",
        "       (     )       ",
    ],
]


class SearchConsole:
    """Console-based interface for mechanical parts search."""

    def __init__(self):
        self.reset_state()
        self._frame = 0
        self._at_menu = False
        self._cat_x = CAT_X_MIN
        self._cat_x_dir = 1  # 1 = right, -1 = left
        self._anim_lock = threading.Lock()
        self._anim_thread = None
        self._anim_running = False

    def reset_state(self):
        """Reset UI state."""
        self.form_file = ""
        self.ref_file = ""
        self.threshold = DEFAULT_THRESHOLD
        self.top_n = DEFAULT_TOP_N
        self.scorer = DEFAULT_SCORER
        self.running = True
        self.searching = False
        self.results = []
        self.form_wb = None
        self.ref_wb = None
        self.index = None
        self._frame = 0
        self._at_menu = False
        self._show_credit = False
        self._cat_x = CAT_X_MIN
        self._cat_x_dir = 1
        self._anim_lock = threading.Lock()
        self._anim_thread = None
        self._anim_running = False

    def clear_screen(self):
        """Clear the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self, title):
        """Print a formatted header."""
        self.clear_screen()
        width = 60
        print("\n" + "=" * width)
        print(f" {title.center(width)} ")
        print("=" * width + "\n")

    def print_divider(self, width=60):
        print("-" * width)

    def print_banner(self, page_title=None):
        """بنر برنامه: گربه رقصان + نام صفحه در کادر زیر آن."""
        self.clear_screen()
        width = BANNER_WIDTH

        # Set current page title for animation redraw
        self._current_page_title = page_title or BANNER_TITLE
        self._show_credit = page_title is None

        # ── گربه رقصان (بالای بنر) ──
        cat = _CAT_FRAMES[self._frame % len(_CAT_FRAMES)]
        for line in cat:
            padded = " " * self._cat_x + line
            print(_c(padded[:width].ljust(width), ACCENT))

        # ── حاشیه تزئینی با نام صفحه ──
        top = "╔" + "═" * (width - 2) + "╗"
        bottom = "╚" + "═" * (width - 2) + "╝"
        title_line = (page_title or BANNER_TITLE).center(width - 2)
        print(_c(top, ACCENT_DIM))
        print(_c("║", ACCENT_DIM) + _c(title_line, ACCENT) + _c("║", ACCENT_DIM))
        # Show credit on main menu only
        if page_title is None:
            print(_c("║", ACCENT_DIM) + _c(BANNER_CREDIT.center(width - 2), ACCENT) + _c("║", ACCENT_DIM))
        print(_c(bottom, ACCENT_DIM))
        print()

    def _anim_worker(self):
        """Background cat animation: advances frame, moves cat horizontally, redraws at menu."""
        while self._anim_running:
            with self._anim_lock:
                # Advance frame
                self._frame = (self._frame + 1) % len(_CAT_FRAMES)
                # Move horizontally
                self._cat_x += self._cat_x_dir * CAT_X_STEP
                if self._cat_x >= CAT_X_MAX:
                    self._cat_x = CAT_X_MAX
                    self._cat_x_dir = -1
                elif self._cat_x <= CAT_X_MIN:
                    self._cat_x = CAT_X_MIN
                    self._cat_x_dir = 1
                # Redraw if at menu
                if self._at_menu and COLORS_ENABLED:
                    self._redraw_header_locked()
            time.sleep(ANIM_DELAY)

    def _redraw_header_locked(self):
        """Redraw cat + page title header without disturbing the input prompt line."""
        cat = _CAT_FRAMES[self._frame]
        parts = ["\x1b[s"]  # save cursor
        # Redraw cat lines with horizontal offset
        for i, line in enumerate(cat, start=1):
            padded = " " * self._cat_x + line
            parts.append(f"\x1b[{i};1H\x1b[K" + _c(padded[:BANNER_WIDTH].ljust(BANNER_WIDTH), ACCENT))
        # Redraw box with page title
        box_start = len(cat) + 1
        top = "╔" + "═" * (BANNER_WIDTH - 2) + "╗"
        bottom = "╚" + "═" * (BANNER_WIDTH - 2) + "╝"
        title_line = getattr(self, '_current_page_title', '').center(BANNER_WIDTH - 2)
        parts.append(f"\x1b[{box_start};1H\x1b[K" + _c(top, ACCENT_DIM))
        parts.append(f"\x1b[{box_start+1};1H\x1b[K" + _c("║", ACCENT_DIM) + _c(title_line, ACCENT) + _c("║", ACCENT_DIM))
        row = box_start + 2
        if getattr(self, '_show_credit', False):
            parts.append(f"\x1b[{row};1H\x1b[K" + _c("║", ACCENT_DIM) + _c(BANNER_CREDIT.center(BANNER_WIDTH - 2), ACCENT) + _c("║", ACCENT_DIM))
            row += 1
        parts.append(f"\x1b[{row};1H\x1b[K" + _c(bottom, ACCENT_DIM))
        parts.append("\x1b[u")  # restore cursor
        sys.stdout.write("".join(parts))
        sys.stdout.flush()

    def _start_anim(self):
        """Start the animation thread."""
        if self._anim_thread is None or not self._anim_thread.is_alive():
            self._anim_running = True
            self._anim_thread = threading.Thread(target=self._anim_worker, daemon=True)
            self._anim_thread.start()

    def _stop_anim(self):
        """Stop the animation thread."""
        self._anim_running = False

    def select_file(self, title, file_type):
        """Handle file selection through console input.

        Lists available .xlsx files in the project directory so the user
        can pick by number, or accepts a full file path.
        """
        current = self.form_file if file_type == 'form' else self.ref_file
        self.print_divider()
        print(f" {title} ".center(60))
        self.print_divider()
        print(f" currently: {current or '[not selected]'}")
        print()

        # List Excel files in the project directory
        base_dir = Path(__file__).parent
        xlsx_files = sorted(base_dir.glob("*.xlsx"))

        if xlsx_files:
            print("Available Excel files:")
            for i, f in enumerate(xlsx_files, 1):
                size_mb = f.stat().st_size / (1024 * 1024)
                marker = "  <-- current" if str(f) == current else ""
                print(f"  [{i}] {f.name}  ({size_mb:.1f} MB){marker}")
            print()

        print("Options:")
        if xlsx_files:
            print(f"  - Enter a number (1-{len(xlsx_files)}) to select from the list")
        print("  - Or enter a full file path")
        print("  - Press Enter (empty) or 'q' to cancel")
        print()

        while True:
            choice = input("Your choice: ").strip().strip('"')

            if not choice or choice.lower() == 'q':
                print("Cancelled.")
                time.sleep(1)
                return ""

            # Selection by number from the list
            if choice.isdigit() and xlsx_files:
                idx = int(choice) - 1
                if 0 <= idx < len(xlsx_files):
                    return str(xlsx_files[idx])
                print(f"Invalid number. Enter 1-{len(xlsx_files)} or a full path.")
                continue

            # Selection by full path
            if os.path.exists(choice):
                return choice

            print(f"File not found: {choice}")
            print("Try again, or press Enter to cancel.")

    def run_search(self):
        """Run the search engine with current settings."""
        if not self.form_file or not self.ref_file:
            print("\nError: Both files must be selected!")
            time.sleep(1)
            return

        self.searching = True
        self.results = []
        elapsed = 0.0

        try:
            print("\nBuilding index...")
            self.index = build_index(total_file=self.ref_file)

            print("Loading form file...")
            self.form_wb = openpyxl.load_workbook(self.form_file)
            ws_form = self.form_wb.worksheets[0]

            # Auto-detect form structure
            from product_search_engine import auto_detect_form_structure
            header_row, desc_col = auto_detect_form_structure(ws_form)

            # Auto-detect product code column (column with "کد" in header)
            code_col = None
            for c in range(1, min(ws_form.max_column, 40) + 1):
                val = ws_form.cell(row=header_row, column=c).value
                if val and "کد" in normalize(str(val)):
                    code_col = c
                    break

            print(f"  Header row: {header_row}, Description column: {desc_col}, Code column: {code_col}")

            # Process each row
            total = 0
            matched = 0
            t0 = time.time()

            for r in range(header_row + 1, ws_form.max_row + 1):
                desc = ws_form.cell(row=r, column=desc_col).value
                if desc is None or not str(desc).strip():
                    continue
                total += 1

                # Get product code from form
                form_code = ""
                if code_col:
                    code_val = ws_form.cell(row=r, column=code_col).value
                    if code_val is not None:
                        form_code = str(code_val).strip()

                query = normalize(str(desc))
                q_dims = extract_dimensions(query)
                q_type = detect_part_type(query)

                scored = self.index.search(query, q_dims, q_type, self.scorer)

                # Count above threshold
                above = []
                for key, score in scored:
                    if score < self.threshold:
                        break
                    title = self.index.raw_map.get(key, "")
                    for label in self.index.codes_of(key):
                        if not any(l == label for l, _, _ in above):
                            above.append((label, score, title))

                # Top-N by score regardless of threshold (one column each in export)
                top5 = []
                for key, score in scored[:self.top_n]:
                    codes = self.index.codes_of(key)
                    label = codes[0] if codes else "(بدون کد)"
                    if len(codes) > 1:
                        label += f" (+{len(codes) - 1})"
                    title = self.index.raw_map.get(key, "")
                    top5.append((label, score, title))

                # Get product label from the best match
                best_label = ""
                if scored:
                    codes = self.index.codes_of(scored[0][0])
                    if codes:
                        best_label = codes[0]

                self.results.append({
                    'row': r,
                    'form_code': form_code,  # Product code from form file
                    'label': best_label,      # Best match label from reference
                    'description': str(desc).strip(),
                    'threshold': self.threshold,
                    'score': scored[0][1] if scored else 0,
                    'above': above[:self.top_n],
                    'top5': top5,
                })

                if scored and scored[0][1] >= self.threshold:
                    matched += 1

                if total % 10 == 0:
                    print(f"  {total} products processed ...")

            # Keep results in input-file order (Excel report follows the form).
            # The console preview sorts a local copy by score in refresh_results_display.

            elapsed = time.time() - t0
            print(f"\nProcessing complete: {total} products, {matched} above threshold ({elapsed:.1f} seconds)")

        except Exception as e:
            print(f"\nError: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.searching = False
            self.refresh_results_display()
            # Export report to Excel
            self.export_report()
            self.show_message("Complete", f"Finished {len(self.results)} results in {elapsed:.1f} seconds", "success")

    def export_report(self):
        """Export search results to an Excel report file named 'FORM FILE name+ report.xlsx'.

        Columns: Form Product Code | Product Label | Description |
                 Top 1 | Top 2 | ... | Top N
        Each of the top-N highest-scoring similar products gets its own column
        (code + similarity % + description), regardless of the threshold.
        """
        if not self.results:
            print("No results to export.")
            return

        if not self.form_file:
            print("Form file not set, cannot determine report filename.")
            return

        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

            # Generate report filename: "FORM FILE name+ report.xlsx"
            form_path = Path(self.form_file)
            report_name = f"{form_path.stem}+ report{form_path.suffix}"
            report_path = form_path.parent / report_name

            # Create workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Similar Products Report"

            # Define styles
            header_font = Font(bold=True, size=12, color="FFFFFF")
            header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            thin_border = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin")
            )
            data_alignment = Alignment(vertical="top", wrap_text=True)

            # Headers: Form Product Code | Product Label | Description | Top 1..Top N
            top_n = self.top_n
            headers = ["Form Product Code", "Product Label", "Description"]
            headers += [f"Top {i}" for i in range(1, top_n + 1)]
            col_widths = [25, 30, 60] + [45] * top_n

            for col_idx, (header, width) in enumerate(zip(headers, col_widths), 1):
                cell = ws.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
                ws.column_dimensions[get_column_letter(col_idx)].width = width

            # Data rows
            for row_idx, result in enumerate(self.results, 2):
                # Form Product Code (from the form file)
                form_code = result.get('form_code', '')
                # Product Label (best match label from reference)
                label = result.get('label', '')
                # Description: full description
                description = result.get('description', '')
                # Top-N by score regardless of threshold: (label, score, title)
                top5 = result.get('top5', [])

                ws.cell(row=row_idx, column=1, value=form_code).border = thin_border
                ws.cell(row=row_idx, column=1).alignment = data_alignment

                ws.cell(row=row_idx, column=2, value=label).border = thin_border
                ws.cell(row=row_idx, column=2).alignment = data_alignment

                ws.cell(row=row_idx, column=3, value=description).border = thin_border
                ws.cell(row=row_idx, column=3).alignment = data_alignment

                # One column per top product: code (score%) + description
                for i in range(top_n):
                    col = 4 + i
                    if i < len(top5):
                        p_label, p_score, p_title = top5[i]
                        text = f"{p_label} ({p_score:g}%)\n{p_title}" if p_title else f"{p_label} ({p_score:g}%)"
                    else:
                        text = ""
                    ws.cell(row=row_idx, column=col, value=text).border = thin_border
                    ws.cell(row=row_idx, column=col).alignment = data_alignment

            # Save
            wb.save(report_path)
            print(f"\nReport saved to: {report_path}")

        except Exception as e:
            print(f"\nError exporting report: {e}")
            import traceback
            traceback.print_exc()

    def refresh_results_display(self):
        """Display results in console."""
        self.print_divider()
        print(f" Results: {len(self.results)} total results ".center(60))
        self.print_divider()

        if not self.results:
            print(" No results found.")
        else:
            # Preview: top by score (local copy — self.results stays in input order)
            by_score = sorted(self.results, key=lambda x: x['score'], reverse=True)
            print(f" Top {min(self.top_n, len(by_score))} results:")
            for i, r in enumerate(by_score[:self.top_n]):
                score = r.get('score', 0)
                desc = r.get('description', 'Unknown')[:40]
                above = r.get('above', [])
                best = above[0][0] if above else '-'
                print(f"  {i+1}. {score:5.1f}%  {desc}  -> {best}")

        self.print_divider()
        print(f" Threshold: {self.threshold}%  |  Top N: {self.top_n}  |  Scorer: {self.scorer}")
        self.print_divider()

    def show_message(self, title, message, msg_type="success"):
        """Show a message dialog in console."""
        self.print_divider()
        print(f" {title.center(60)} ".center(60))
        self.print_divider()
        print(message)
        self.print_divider()
        print("Press Enter to continue...")
        input()
        self.print_divider()

    def save_settings(self):
        """Save current settings to a JSON file."""
        settings = {
            'threshold': self.threshold,
            'top_n': self.top_n,
            'scorer': self.scorer,
        }
        try:
            with open('search_settings.json', 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
            self.show_message(" Saved ", "Settings saved successfully", "success")
        except Exception as e:
            self.show_message("Error", f"Error saving: {e}", "error")

    def load_settings(self):
        """Load settings from JSON file."""
        try:
            with open('search_settings.json', 'r', encoding='utf-8') as f:
                settings = json.load(f)
            self.threshold = settings.get('threshold', DEFAULT_THRESHOLD)
            self.top_n = settings.get('top_n', DEFAULT_TOP_N)
            self.scorer = settings.get('scorer', DEFAULT_SCORER)
            self.show_message(" Loaded ", "Settings loaded successfully", "success")
        except FileNotFoundError:
            self.show_message("Info", "Settings file not found", "info")
        except Exception as e:
            self.show_message("Error", f"Error loading: {e}", "error")

    def run(self):
        """Main console UI loop."""
        ensure_openpyxl()
        init_colors()

        # شروع نخ انیمیشن — گربه همیشه می‌رقصد
        self._start_anim()

        try:
            while self.running:
                # On main menu, show the product matcher title (no page_title arg)
                self.print_banner()

                print("\nMain Menu:")
                print("  [1] Select Form File (product descriptions)")
                print("  [2] Select Reference File (all products index)")
                print("  [3] Run Search")
                print("  [4] Save Settings")
                print("  [5] Load Settings")
                print("  [6] View Help")
                print("  [7] Exit")
                print()

                # هنگام انتظار ورودی، گربه به رقص ادامه می‌دهد
                with self._anim_lock:
                    self._at_menu = True
                try:
                    choice = input("Enter your choice (1-7): ").strip()
                finally:
                    with self._anim_lock:
                        self._at_menu = False

                if choice == '1':
                    path = self.select_file("Form File", "form")
                    if path:
                        self.form_file = path
                elif choice == '2':
                    path = self.select_file("Reference File", "reference")
                    if path:
                        self.ref_file = path
                elif choice == '3':
                    self.run_search()
                elif choice == '4':
                    self.save_settings()
                elif choice == '5':
                    self.load_settings()
                elif choice == '6':
                    self.print_help()
                elif choice == '7':
                    self.running = False
                else:
                    print("Invalid choice. Please try again.")
                    time.sleep(1)
        finally:
            self._stop_anim()

    def print_help(self):
        """Print help information."""
        self.clear_screen()
        self.print_divider()
        print(" Help ".center(60))
        self.print_divider()
        print("""
        1. Select Form File - Choose your Excel file with product descriptions
        2. Select Reference File - Choose the index/database Excel file
        3. Run Search - Start the mechanical parts search
        4. Save Settings - Save threshold, top-n, and scorer preferences
        5. Load Settings - Load previously saved settings
        6. Exit - Close the application

        Controls during search:
        - View progress in real-time
        - Results shown with similarity scores and part types
        """)
        self.print_divider()
        input("Press Enter to continue...")
        self.clear_screen()


def cli_main():
    """CLI entry point without UI for testing."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description='Motor Jestjoei-e Qateh-Mekani - Mechanical Parts Search')
    parser.add_argument('form_file', nargs='?', help='Excel file with product descriptions to search')
    parser.add_argument('ref_file', nargs='?', help='Excel file with reference/index of all products')
    parser.add_argument('--threshold', type=float, default=DEFAULT_THRESHOLD, help='Similarity threshold %')
    parser.add_argument('--top-n', type=int, default=DEFAULT_TOP_N, help='Number of top results')
    parser.add_argument('--scorer', choices=['blend', 'token_set', 'wratio', 'token_sort', 'ratio'], default=DEFAULT_SCORER)

    args = parser.parse_args()

    # If files provided, run search directly
    if args.form_file and args.ref_file:
        print(f"\n=== Mechanical Parts Search Engine ===\n")
        print(f"Threshold: {args.threshold}%  |  Top N: {args.top_n}  |  Scorer: {args.scorer}\n")

        try:
            # Load reference index
            print("Loading reference file...")
            from product_search_engine import build_index
            index = build_index(total_file=args.ref_file)

            # Process form
            print("Processing form...")
            import openpyxl
            wb = openpyxl.load_workbook(args.form_file, read_only=True, data_only=True)
            ws = wb.worksheets[0]

            from product_search_engine import auto_detect_form_structure, normalize, extract_dimensions, detect_part_type
            header_row, desc_col = auto_detect_form_structure(ws)
            print(f"  Header row: {header_row}, Description column: {desc_col}")

            total = 0
            matched = 0
            t0 = time.time()

            for r in range(header_row + 1, ws.max_row + 1):
                desc = ws.cell(row=r, column=desc_col).value
                if desc is None or not str(desc).strip():
                    continue
                total += 1
                query = normalize(str(desc))
                q_dims = extract_dimensions(query)
                q_type = detect_part_type(query)

                scored = index.search(query, q_dims, q_type, args.scorer)

                above = []
                for key, score in scored:
                    if score < args.threshold:
                        break
                    for label in index.codes_of(key):
                        if not any(l == label for l, _ in above):
                            above.append((label, score))

                # Print top results
                print(f"  Row {r}: {str(desc)[:50]}...")
                for i in range(min(args.top_n, len(above))):
                    label, score = above[i]
                    print(f"    {i+1}. {label}: {score:.1f}%")

                if above and above[0][1] >= args.threshold:
                    matched += 1

            elapsed = time.time() - t0
            print(f"\nResults: {total} products processed, {matched} above threshold ({elapsed:.1f} seconds)")

        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
    else:
        # Start console UI
        console = SearchConsole()
        console.run()


if __name__ == "__main__":
    cli_main()