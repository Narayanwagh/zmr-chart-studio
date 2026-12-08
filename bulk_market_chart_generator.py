"""
bulk_market_chart_generator.py
Main orchestration module providing both a Command-Line Interface (CLI)
and a Graphical User Interface (GUI) for bulk market research report extraction
and generation of THREE PNG images per market:
1. [Market Name].png (Market Revenue Chart)
2. [Market Name]-segment.png (Market Segmentation Infographic)
3. [Market Name]-DROs.png (Drivers, Restraints & Opportunities Infographic)
"""

import os
import sys
import argparse
import threading
import subprocess
from typing import Dict, Any, List, Optional, Callable

# Local modules
from excel_reader import ExcelReader
from report_extractor import ReportExtractor
from market_data_parser import MarketDataParser
from annual_value_calculator import AnnualValueCalculator
from chart_generator import ChartGenerator
from segment_infographic_generator import SegmentInfographicGenerator
from dro_infographic_generator import DROInfographicGenerator
from segment_pie_generator import SegmentPieGenerator
from geography_generator import GeographyGenerator
from docx_generator import DocxTOCGenerator
from file_manager import FileManager, to_slug


APP_VERSION = "1.2.5"
GITHUB_REPO = "Narayanwagh/zmr-chart-studio"
GITHUB_BRANCH = "main"
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_app_config() -> Dict[str, str]:
    import json
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_app_config(cfg: Dict[str, str]):
    import json
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass

class BulkMarketChartEngine:
    def __init__(
        self,
        output_dir: str = "Market_Charts",
        source_attribution: str = "Zion Market Research",
        logo_path: Optional[str] = None,
        timeout: int = 20
    ):
        self.output_dir = output_dir
        self.source_attribution = source_attribution
        self.logo_path = logo_path or os.path.join(os.path.dirname(__file__), "assets", "company_logo.png")
        self.timeout = timeout

        self.file_manager = FileManager(base_output_dir=self.output_dir)
        self.extractor = ReportExtractor(timeout=self.timeout)
        self.parser = MarketDataParser()
        self.calculator = AnnualValueCalculator()
        self.chart_generator = ChartGenerator(
            logo_path=self.logo_path,
            source_attribution=self.source_attribution
        )
        self.segment_generator = SegmentInfographicGenerator(
            logo_path=self.logo_path,
            source_attribution=self.source_attribution
        )
        self.dro_generator = DROInfographicGenerator(
            logo_path=self.logo_path,
            source_attribution=self.source_attribution
        )
        self.segment_pie_generator = SegmentPieGenerator(
            logo_path=self.logo_path,
            source_attribution=self.source_attribution
        )
        self.geography_generator = GeographyGenerator(
            logo_path=self.logo_path,
            source_attribution=self.source_attribution
        )
        self.docx_generator = DocxTOCGenerator(
            source_attribution=self.source_attribution
        )

    def process_workbook(
        self,
        excel_path: str,
        progress_callback: Optional[Callable[[int, int, Dict[str, Any]], None]] = None,
        log_callback: Optional[Callable[[str], None]] = None,
        selected_outputs: Optional[Dict[str, bool]] = None
    ) -> Dict[str, int]:
        """
        Sequentially processes all report links from the given Excel workbook,
        generating only the selected outputs per market report.
        """
        opts = {
            "main": True,
            "segment_overview": True,
            "dro": True,
            "segment_pies": True,
            "geography": True,
            "docx": True
        }
        if selected_outputs:
            opts.update(selected_outputs)
        def log(msg: str):
            if log_callback:
                log_callback(msg)
            else:
                print(msg)

        log(f"[*] Reading Excel workbook: {excel_path}")
        reader = ExcelReader(excel_path)
        reports = reader.read_reports()

        total = len(reports)
        log(f"[*] Identified {total} unique report link(s).")
        if total == 0:
            log("[!] No valid URLs found in the workbook.")
            return {"total": 0, "success": 0, "failed": 0, "review": 0}

        success_count = 0
        failed_count = 0
        review_count = 0

        for idx, item in enumerate(reports, start=1):
            url = item["url"]
            hint_name = item.get("market_name", "")
            log(f"\n[{idx}/{total}] Processing: {url}")

            entry = {
                "serial_number": idx,
                "market_name": hint_name,
                "url": url,
                "base_year": "",
                "base_value": "",
                "forecast_year": "",
                "forecast_value": "",
                "cagr": None,
                "cagr_period": "",
                "currency": "USD",
                "unit": "Billion",
                "intermediate_source": "Estimated",
                "implied_cagr": None,
                "cagr_discrepancy": None,
                "extraction_status": "FAILED",
                "revenue_chart_status": "FAILED",
                "segment_status": "FAILED",
                "dro_status": "FAILED",
                "revenue_chart_path": "",
                "segment_path": "",
                "dro_path": "",
                "error_message": ""
            }

            try:
                # 1. Fetch web/PDF content (once per report)
                extracted = self.extractor.extract(url)
                if not extracted.get("success"):
                    err = extracted.get("error") or "Failed to retrieve webpage content"
                    log(f"    [!] Error: {err}")
                    entry["error_message"] = err
                    entry["extraction_status"] = "FAILED"
                    failed_count += 1
                    if progress_callback:
                        progress_callback(idx, total, entry)
                    continue

                # 2. Parse statistics & infographic datasets
                parsed_data = self.parser.parse(extracted, hint_market_name=hint_name)
                entry["market_name"] = parsed_data.get("market_name", hint_name or "Unknown Market")
                entry["base_year"] = parsed_data.get("base_year")
                entry["base_value"] = parsed_data.get("base_value")
                entry["forecast_year"] = parsed_data.get("forecast_year")
                entry["forecast_value"] = parsed_data.get("forecast_value")
                entry["cagr"] = parsed_data.get("cagr")
                entry["cagr_period"] = parsed_data.get("cagr_period")
                entry["currency"] = parsed_data.get("currency", "USD")
                entry["unit"] = parsed_data.get("unit", "Billion")
                entry["extraction_status"] = parsed_data.get("status", "NEEDS REVIEW")

                if parsed_data.get("status") == "NEEDS REVIEW":
                    reasons = ", ".join(parsed_data.get("review_reasons", []))
                    log(f"    [?] NEEDS REVIEW: {reasons}")
                    entry["error_message"] = f"Needs Review: {reasons}"
                    entry["revenue_chart_status"] = "SKIPPED"
                    entry["segment_status"] = "SKIPPED"
                    entry["dro_status"] = "SKIPPED"
                    review_count += 1
                    if progress_callback:
                        progress_callback(idx, total, entry)
                    continue

                # 3. Calculate intermediate annual values & implied CAGR
                timeline_data = self.calculator.compute_timeline(parsed_data)
                # Ensure footnote is empty per Requirement 1
                timeline_data["footnote"] = ""
                entry["intermediate_source"] = timeline_data.get("intermediate_source", "Estimated")
                entry["implied_cagr"] = timeline_data.get("implied_cagr")
                entry["cagr_discrepancy"] = timeline_data.get("cagr_discrepancy")

                # 4. Prepare directory & paths for all THREE PNGs
                market_folder = self.file_manager.prepare_market_folder(timeline_data["market_name"])
                chart_path, segment_path, dro_path = self.file_manager.get_market_image_paths(
                    market_folder, timeline_data["market_name"]
                )

                # Output 1: Revenue Chart ([Market Name].png)
                if opts.get("main", True):
                    try:
                        self.chart_generator.generate_chart(timeline_data, chart_path)
                        entry["revenue_chart_status"] = "SUCCESS"
                        entry["revenue_chart_path"] = chart_path
                    except Exception as ex_chart:
                        entry["revenue_chart_status"] = f"FAILED: {str(ex_chart)}"
                        log(f"    [!] Error generating revenue chart: {str(ex_chart)}")
                else:
                    entry["revenue_chart_status"] = "SKIPPED"

                # Output 2: Segmentation Infographic ([Market Name]-segment.png)
                if opts.get("segment_overview", True):
                    try:
                        self.segment_generator.generate_infographic(timeline_data, segment_path)
                        entry["segment_status"] = "SUCCESS"
                        entry["segment_path"] = segment_path
                    except Exception as ex_seg:
                        entry["segment_status"] = f"FAILED: {str(ex_seg)}"
                        log(f"    [!] Error generating segmentation infographic: {str(ex_seg)}")
                else:
                    entry["segment_status"] = "SKIPPED"

                # Output 3: DRO Infographic ([Market Name]-DROs.png)
                if opts.get("dro", True):
                    try:
                        self.dro_generator.generate_infographic(timeline_data, dro_path)
                        entry["dro_status"] = "SUCCESS"
                        entry["dro_path"] = dro_path
                    except Exception as ex_dro:
                        entry["dro_status"] = f"FAILED: {str(ex_dro)}"
                        log(f"    [!] Error generating DRO infographic: {str(ex_dro)}")
                else:
                    entry["dro_status"] = "SKIPPED"

                # Output 4: Individual Segment Pie & Doughnut Charts ([Market Name]-[Segment].png)
                folder_base = os.path.basename(market_folder)
                if opts.get("segment_pies", True):
                    try:
                        pie_paths = self.segment_pie_generator.generate_all_segment_pies(timeline_data, market_folder, folder_base)
                        log(f"    [4] Segment Pie & Doughnut Charts Generated: {len(pie_paths)} image(s)")
                    except Exception as ex_pie:
                        log(f"    [!] Error generating segment pies: {str(ex_pie)}")

                # Output 5: Geographical Regional Analysis ([market-slug]-by-region.png)
                mkt_slug = to_slug(folder_base)
                if opts.get("geography", True):
                    geo_path = os.path.join(market_folder, f"{mkt_slug}-by-region.png")
                    try:
                        self.geography_generator.generate_geography(timeline_data, geo_path)
                        log(f"    [5] Geography Generated: SUCCESS -> {os.path.basename(geo_path)}")
                    except Exception as ex_geo:
                        log(f"    [!] Error generating geography image: {str(ex_geo)}")

                # Output 6: Word Document (TOC, List of Figures & List of Tables)
                if opts.get("docx", True):
                    docx_path = os.path.join(market_folder, f"{mkt_slug}-toc-figures-tables.docx")
                    try:
                        self.docx_generator.generate_docx(timeline_data, docx_path)
                        log(f"    [6] Word TOC/Figures/Tables Generated: SUCCESS -> {os.path.basename(docx_path)}")
                    except Exception as ex_docx:
                        log(f"    [!] Error generating Word document: {str(ex_docx)}")

                # Check overall success
                if "FAILED" not in (entry["revenue_chart_status"], entry["segment_status"], entry["dro_status"]):
                    success_count += 1
                else:
                    failed_count += 1

                log(f"    Market Name: {timeline_data['market_name']}")
                log(f"    Base Year Value: {timeline_data['currency']} {timeline_data['base_value']} {timeline_data['unit']} ({timeline_data['base_year']})")
                log(f"    Forecast Year Value: {timeline_data['currency']} {timeline_data['forecast_value']} {timeline_data['unit']} ({timeline_data['forecast_year']})")
                log(f"    Source CAGR: {timeline_data['cagr']}% ({timeline_data['cagr_period']})")
                log(f"    Key Players: {len(timeline_data.get('key_players', []))} detected")
                log(f"    Segments: {len(timeline_data.get('segmentations', {}))} categories detected")
                log(f"    DROs: {len(timeline_data.get('drivers', []))} drivers, {len(timeline_data.get('restraints', []))} restraints, {len(timeline_data.get('opportunities', []))} opportunities")
                log(f"    [1] Chart Generated: {entry['revenue_chart_status']} -> {os.path.basename(chart_path)}")
                log(f"    [2] Segment Generated: {entry['segment_status']} -> {os.path.basename(segment_path)}")
                log(f"    [3] DRO Generated: {entry['dro_status']} -> {os.path.basename(dro_path)}")
                log(f"    Output Folder: {market_folder}")

            except Exception as ex:
                log(f"    [!] Unexpected error: {str(ex)}")
                entry["error_message"] = str(ex)
                failed_count += 1
            finally:
                self.file_manager.append_log_entry(entry)
                if progress_callback:
                    progress_callback(idx, total, entry)

        log("\n" + "=" * 50)
        log(f"Processing Complete! Total: {total} | Success: {success_count} | Review: {review_count} | Failed: {failed_count}")
        log(f"Master Processing Log: {self.file_manager.log_path}")
        log("=" * 50)

        return {
            "total": total,
            "success": success_count,
            "review": review_count,
            "failed": failed_count
        }


# ==========================================
# GUI IMPLEMENTATION (Tkinter)
# ==========================================
def launch_gui(default_excel: str = ""):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    from PIL import Image, ImageTk

    # Ensure Windows Taskbar displays ZMR icon instead of default Python icon
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ZionMarketResearch.ZMRChartStudio.App.1")
        except Exception:
            pass

    root = tk.Tk()
    root.title(f"ZMR Chart Automation Studio v{APP_VERSION} - Zion Market Research & Vipin")
    root.geometry("860x700")
    root.minsize(720, 580)

    # Set Window & Taskbar Icon
    icon_path = os.path.join(os.path.dirname(__file__), "assets", "zmr_badge_icon.ico")
    if not os.path.exists(icon_path):
        icon_path = os.path.join(os.path.dirname(__file__), "assets", "app_icon.ico")
    if os.path.exists(icon_path):
        try:
            root.iconbitmap(icon_path)
            ico_pil = Image.open(icon_path).convert("RGBA")
            ico_photo = ImageTk.PhotoImage(ico_pil)
            root.iconphoto(True, ico_photo)
            root._ico_photo = ico_photo
        except Exception:
            pass

    # Styling
    style = ttk.Style(root)
    style.theme_use("clam")
    root.configure(bg="#f1f5f9")

    # Header Frame with Zion Logo & Attribution
    header_frame = tk.Frame(root, bg="#0b1e36", height=75)
    header_frame.pack(fill="x")

    # Logo on left of header
    logo_file = os.path.join(os.path.dirname(__file__), "assets", "company_logo.png")
    header_logo_photo = None
    if os.path.exists(logo_file):
        try:
            pil_logo = Image.open(logo_file).convert("RGBA")
            lw, lh = pil_logo.size
            target_h = 48
            target_w = int(lw * (target_h / float(lh)))
            resized_logo = pil_logo.resize((target_w, target_h), Image.Resampling.LANCZOS)
            header_logo_photo = ImageTk.PhotoImage(resized_logo)
            logo_label = tk.Label(header_frame, image=header_logo_photo, bg="#0b1e36")
            logo_label.image = header_logo_photo
            logo_label.pack(side="left", padx=16, pady=10)
        except Exception:
            pass

    header_text_frame = tk.Frame(header_frame, bg="#0b1e36")
    header_text_frame.pack(side="left", padx=8, pady=8)

    title_lbl = tk.Label(
        header_text_frame,
        text=f"ZION MARKET RESEARCH (ZMR) — CHART & INFOGRAPHIC STUDIO (v{APP_VERSION})",
        font=("Segoe UI", 12, "bold"),
        fg="#ffffff",
        bg="#0b1e36"
    )
    title_lbl.pack(anchor="w")

    attrib_lbl = tk.Label(
        header_text_frame,
        text="Owner: Zion Market Research (ZMR)   |   Developed by Vipin",
        font=("Segoe UI", 8, "italic"),
        fg="#93c5fd",
        bg="#0b1e36"
    )
    attrib_lbl.pack(anchor="w", pady=2)

    # Check for Updates button on right of header
    def parse_ver(v_str: str):
        try:
            return tuple(int(x) for x in v_str.strip().split("."))
        except Exception:
            return (0,)

    def perform_self_update(new_ver: str):
        import io
        import re
        import zipfile
        import shutil
        import requests

        append_log(f"\n[*] Downloading update v{new_ver}...")
        zip_url = f"https://github.com/{GITHUB_REPO}/archive/refs/heads/{GITHUB_BRANCH}.zip"
        resp = requests.get(zip_url, timeout=30)
        resp.raise_for_status()

        app_dir = os.path.dirname(os.path.abspath(__file__))
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            names = zf.namelist()
            root_prefix = names[0].split("/")[0] + "/"
            for member in names:
                if member.endswith("/") or not member.startswith(root_prefix):
                    continue
                rel_path = member[len(root_prefix):]
                if not rel_path or rel_path.startswith("Market_Charts/"):
                    continue
                dest_path = os.path.join(app_dir, rel_path)
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                with zf.open(member) as src_f, open(dest_path, "wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)

        # Install any newly added pip packages if running in Python source/venv
        req_file = os.path.join(app_dir, "requirements.txt")
        if os.path.exists(req_file) and not getattr(sys, "frozen", False):
            append_log("[*] Checking Python dependencies...")
            subprocess.run([sys.executable, "-m", "pip", "install", "-r", req_file, "--quiet"], check=False)

        # Refresh Desktop shortcut icon to new zmr_badge_icon.ico
        if sys.platform == "win32":
            try:
                new_ico = os.path.join(app_dir, "assets", "zmr_badge_icon.ico")
                desktop_lnk = os.path.join(os.path.expanduser("~"), "Desktop", "ZMR Chart Studio.lnk")
                if os.path.exists(new_ico) and os.path.exists(desktop_lnk):
                    ps_cmd = (
                        f"$sh = New-Object -ComObject WScript.Shell; "
                        f"$sc = $sh.CreateShortcut('{desktop_lnk}'); "
                        f"$sc.IconLocation = '{new_ico}, 0'; "
                        f"$sc.Save()"
                    )
                    subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=False)
                    import ctypes
                    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)
            except Exception:
                pass

        append_log(f"[+] Updated successfully to v{new_ver}! Restarting...")
        messagebox.showinfo("Update Complete", f"Updated to v{new_ver}!\nThe application will now restart.")
        root.destroy()
        os.execv(sys.executable, [sys.executable] + sys.argv)

    def check_for_updates(silent: bool = False):
        def _worker():
            import re
            import requests
            try:
                raw_url = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{GITHUB_BRANCH}/bulk_market_chart_generator.py"
                r = requests.get(raw_url, timeout=10)
                if r.status_code != 200:
                    if not silent:
                        root.after(0, lambda: messagebox.showwarning("Update Check", "Could not reach the update server to check for updates."))
                    return
                m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', r.text)
                if not m:
                    return
                remote_ver = m.group(1)
                if parse_ver(remote_ver) > parse_ver(APP_VERSION):
                    def _prompt():
                        update_btn.config(text=f"Update to v{remote_ver}!", bg="#16a34a")
                        ans = messagebox.askyesno(
                            "Update Available",
                            f"A new version (v{remote_ver}) is available!\nCurrent version: v{APP_VERSION}\n\nDo you want to download and install it now?"
                        )
                        if ans:
                            try:
                                perform_self_update(remote_ver)
                            except Exception as ex_upd:
                                messagebox.showerror("Update Failed", f"Could not complete update:\n{str(ex_upd)}")
                    root.after(0, _prompt)
                elif not silent:
                    root.after(0, lambda: messagebox.showinfo("Up to Date", f"You are already running the latest version (v{APP_VERSION})."))
            except Exception as ex_chk:
                if not silent:
                    root.after(0, lambda: messagebox.showwarning("Update Check", f"Update check failed:\n{str(ex_chk)}"))

        threading.Thread(target=_worker, daemon=True).start()

    update_btn = tk.Button(
        header_frame,
        text="Check for Updates",
        font=("Segoe UI", 8, "bold"),
        bg="#0f766e",
        fg="#ffffff",
        padx=10,
        pady=5,
        relief="flat",
        cursor="hand2",
        command=lambda: check_for_updates(silent=False)
    )
    update_btn.pack(side="right", padx=(4, 16), pady=18)

    def open_settings_dialog():
        win = tk.Toplevel(root)
        win.title("Default Directory Settings")
        win.geometry("540x210")
        win.resizable(False, False)
        win.configure(bg="#f8fafc")
        win.transient(root)
        win.grab_set()

        cfg = load_app_config()
        tk.Label(win, text="Default Excel Directory:", bg="#f8fafc", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", padx=14, pady=(18, 6))
        ex_dir_entry = tk.Entry(win, font=("Segoe UI", 9), width=42)
        ex_dir_entry.insert(0, cfg.get("default_excel_dir", os.path.join(os.path.expanduser("~"), "Desktop")))
        ex_dir_entry.grid(row=0, column=1, padx=6, pady=(18, 6))
        tk.Button(win, text="Browse", font=("Segoe UI", 8), command=lambda: (
            lambda d: (ex_dir_entry.delete(0, tk.END), ex_dir_entry.insert(0, d)) if d else None
        )(filedialog.askdirectory())).grid(row=0, column=2, padx=8, pady=(18, 6))

        tk.Label(win, text="Default Output Directory:", bg="#f8fafc", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", padx=14, pady=6)
        out_dir_entry = tk.Entry(win, font=("Segoe UI", 9), width=42)
        out_dir_entry.insert(0, cfg.get("default_output_dir", os.path.abspath("Market_Charts")))
        out_dir_entry.grid(row=1, column=1, padx=6, pady=6)
        tk.Button(win, text="Browse", font=("Segoe UI", 8), command=lambda: (
            lambda d: (out_dir_entry.delete(0, tk.END), out_dir_entry.insert(0, d)) if d else None
        )(filedialog.askdirectory())).grid(row=1, column=2, padx=8, pady=6)

        def save_settings():
            new_cfg = {
                "default_excel_dir": ex_dir_entry.get().strip(),
                "default_output_dir": out_dir_entry.get().strip()
            }
            save_app_config(new_cfg)
            if new_cfg["default_output_dir"]:
                output_entry.delete(0, tk.END)
                output_entry.insert(0, new_cfg["default_output_dir"])
            if new_cfg["default_excel_dir"] and os.path.isdir(new_cfg["default_excel_dir"]):
                for nm in ["ZMR_IMAGE_AUTO.xlsx", "ZMR_IMAGE_AUTO.xlsm", "zionmarketresearch.xlsx"]:
                    cand_p = os.path.join(new_cfg["default_excel_dir"], nm)
                    if os.path.exists(cand_p):
                        excel_entry.delete(0, tk.END)
                        excel_entry.insert(0, cand_p)
                        break
            messagebox.showinfo("Settings Saved", "Default directories saved successfully!")
            win.destroy()

        tk.Button(win, text="Save Settings", font=("Segoe UI", 9, "bold"), bg="#0f766e", fg="#ffffff", padx=14, pady=6, relief="flat", command=save_settings).grid(row=2, column=1, pady=18)

    settings_btn = tk.Button(
        header_frame,
        text="⚙ Settings",
        font=("Segoe UI", 8, "bold"),
        bg="#334155",
        fg="#ffffff",
        padx=10,
        pady=5,
        relief="flat",
        cursor="hand2",
        command=open_settings_dialog
    )
    settings_btn.pack(side="right", padx=4, pady=18)

    # Silent update check 1.5s after launch
    root.after(1500, lambda: check_for_updates(silent=True))

    main_frame = tk.Frame(root, bg="#f1f5f9", padx=16, pady=8)
    main_frame.pack(fill="both", expand=True)

    # Configuration Frame
    inputs_frame = tk.LabelFrame(main_frame, text=" Configuration & Workbook Input ", font=("Segoe UI", 9, "bold"), bg="#ffffff", padx=12, pady=8)
    inputs_frame.pack(fill="x", pady=4)

    # Auto-detect Excel file from configured directory or Desktop
    app_cfg = load_app_config()
    excel_search_dir = app_cfg.get("default_excel_dir") or os.path.join(os.path.expanduser("~"), "Desktop")
    candidate_files = [
        os.path.join(excel_search_dir, "ZMR_IMAGE_AUTO.xlsx"),
        os.path.join(excel_search_dir, "ZMR_IMAGE_AUTO.xlsm"),
        os.path.join(excel_search_dir, "zionmarketresearch.xlsx"),
        os.path.join(excel_search_dir, "zionmarketresearch.xlsm")
    ]
    detected_excel = default_excel
    if not detected_excel:
        for cand in candidate_files:
            if os.path.exists(cand):
                detected_excel = cand
                break
    if not detected_excel:
        detected_excel = os.path.join(excel_search_dir, "ZMR_IMAGE_AUTO.xlsx")

    # Row 1: Excel File
    tk.Label(inputs_frame, text="Excel File Path:", bg="#ffffff", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=4)
    excel_entry = tk.Entry(inputs_frame, font=("Segoe UI", 9), width=52)
    excel_entry.grid(row=0, column=1, sticky="ew", padx=6, pady=4)
    excel_entry.insert(0, detected_excel)

    def browse_excel():
        path = filedialog.askopenfilename(filetypes=[("Excel Files", "*.xlsx *.xlsm"), ("All Files", "*.*")])
        if path:
            excel_entry.delete(0, tk.END)
            excel_entry.insert(0, path)

    browse_btn = tk.Button(inputs_frame, text="Browse...", command=browse_excel, bg="#e2e8f0", font=("Segoe UI", 8), padx=8)
    browse_btn.grid(row=0, column=2, padx=4, pady=4)

    # Row 2: Output Directory
    tk.Label(inputs_frame, text="Output Directory:", bg="#ffffff", font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=4)
    output_entry = tk.Entry(inputs_frame, font=("Segoe UI", 9), width=52)
    default_out = app_cfg.get("default_output_dir") or os.path.abspath("Market_Charts")
    output_entry.insert(0, default_out)
    output_entry.grid(row=1, column=1, sticky="ew", padx=6, pady=4)

    def browse_out():
        path = filedialog.askdirectory()
        if path:
            output_entry.delete(0, tk.END)
            output_entry.insert(0, path)

    browse_out_btn = tk.Button(inputs_frame, text="Browse...", command=browse_out, bg="#e2e8f0", font=("Segoe UI", 8), padx=8)
    browse_out_btn.grid(row=1, column=2, padx=4, pady=4)

    # Row 3: Source Attribution
    tk.Label(inputs_frame, text="Source Attribution:", bg="#ffffff", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=4)
    source_entry = tk.Entry(inputs_frame, font=("Segoe UI", 9), width=52)
    source_entry.insert(0, "Zion Market Research")
    source_entry.grid(row=2, column=1, sticky="ew", padx=6, pady=4)

    # Row 4: Logo Image
    tk.Label(inputs_frame, text="Company Logo Path:", bg="#ffffff", font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=4)
    logo_entry = tk.Entry(inputs_frame, font=("Segoe UI", 9), width=52)
    default_logo = os.path.join(os.path.dirname(__file__), "assets", "company_logo.png")
    if os.path.exists(default_logo):
        logo_entry.insert(0, os.path.abspath(default_logo))
    logo_entry.grid(row=3, column=1, sticky="ew", padx=6, pady=4)

    def browse_logo():
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp"), ("All Files", "*.*")])
        if path:
            logo_entry.delete(0, tk.END)
            logo_entry.insert(0, path)

    browse_logo_btn = tk.Button(inputs_frame, text="Browse...", command=browse_logo, bg="#e2e8f0", font=("Segoe UI", 8), padx=8)
    browse_logo_btn.grid(row=3, column=2, padx=4, pady=4)

    inputs_frame.columnconfigure(1, weight=1)

    # Output Selection Checkboxes (all ticked by default)
    outputs_frame = tk.LabelFrame(main_frame, text=" Select Outputs to Generate ", font=("Segoe UI", 9, "bold"), bg="#ffffff", padx=10, pady=6)
    outputs_frame.pack(fill="x", pady=4)

    var_main = tk.BooleanVar(value=True)
    var_seg_overview = tk.BooleanVar(value=True)
    var_dro = tk.BooleanVar(value=True)
    var_seg_pies = tk.BooleanVar(value=True)
    var_geo = tk.BooleanVar(value=True)
    var_docx = tk.BooleanVar(value=True)

    cb_items = [
        ("Main Image (Revenue)", var_main),
        ("Segment Overview", var_seg_overview),
        ("DROs", var_dro),
        ("Segment Pie & Doughnut", var_seg_pies),
        ("Geographical Map", var_geo),
        ("Word TOC & Tables", var_docx),
    ]
    for c_idx, (lbl_txt, var_obj) in enumerate(cb_items):
        tk.Checkbutton(
            outputs_frame, text=lbl_txt, variable=var_obj,
            bg="#ffffff", font=("Segoe UI", 8, "bold"),
            activebackground="#ffffff", selectcolor="#ecfdf5"
        ).grid(row=0, column=c_idx, padx=6, pady=2, sticky="w")

    # Action & Counters Frame
    action_frame = tk.Frame(main_frame, bg="#f1f5f9")
    action_frame.pack(fill="x", pady=6)

    counter_frame = tk.Frame(action_frame, bg="#ffffff", relief="solid", bd=1, padx=10, pady=6)
    counter_frame.pack(side="left", fill="x", expand=True)

    success_var = tk.StringVar(value="Markets Completed: 0")
    review_var = tk.StringVar(value="Needs Review: 0")
    failed_var = tk.StringVar(value="Failed: 0")
    total_var = tk.StringVar(value="Total Reports: 0")

    tk.Label(counter_frame, textvariable=total_var, font=("Segoe UI", 9, "bold"), fg="#1e293b", bg="#ffffff").pack(side="left", padx=8)
    tk.Label(counter_frame, textvariable=success_var, font=("Segoe UI", 9, "bold"), fg="#15803d", bg="#ffffff").pack(side="left", padx=8)
    tk.Label(counter_frame, textvariable=review_var, font=("Segoe UI", 9, "bold"), fg="#b45309", bg="#ffffff").pack(side="left", padx=8)
    tk.Label(counter_frame, textvariable=failed_var, font=("Segoe UI", 9, "bold"), fg="#b91c1c", bg="#ffffff").pack(side="left", padx=8)

    # Generate button
    start_btn = tk.Button(
        action_frame,
        text="Generate",
        font=("Segoe UI", 10, "bold"),
        bg="#1d4ed8",
        fg="#ffffff",
        padx=20,
        pady=7,
        relief="flat",
        cursor="hand2"
    )
    start_btn.pack(side="right", padx=6)

    def open_output_folder():
        out_dir = output_entry.get().strip()
        if os.path.exists(out_dir):
            if sys.platform == "win32":
                os.startfile(out_dir)
            else:
                subprocess.Popen(["xdg-open", out_dir])
        else:
            messagebox.showinfo("Folder Notice", f"Output folder does not exist yet:\n{out_dir}")

    open_btn = tk.Button(
        action_frame,
        text="Open Output Folder",
        font=("Segoe UI", 9, "bold"),
        bg="#e2e8f0",
        fg="#1e293b",
        padx=10,
        pady=7,
        relief="flat",
        cursor="hand2",
        command=open_output_folder
    )
    open_btn.pack(side="right", padx=6)

    # Progress bar
    progress_bar = ttk.Progressbar(main_frame, orient="horizontal", mode="determinate")
    progress_bar.pack(fill="x", pady=4)

    # Log text view
    log_frame = tk.LabelFrame(main_frame, text=" Live Execution Activity ", font=("Segoe UI", 9, "bold"), bg="#ffffff", padx=8, pady=8)
    log_frame.pack(fill="both", expand=True, pady=4)

    log_text = tk.Text(log_frame, wrap="word", font=("Consolas", 8), bg="#0f172a", fg="#e2e8f0", insertbackground="#ffffff")
    log_scroll = ttk.Scrollbar(log_frame, command=log_text.yview)
    log_text.configure(yscrollcommand=log_scroll.set)
    log_scroll.pack(side="right", fill="y")
    log_text.pack(side="left", fill="both", expand=True)

    # Footer Attribution
    footer_lbl = tk.Label(
        main_frame,
        text=f"ZMR Chart Automation Studio v{APP_VERSION}  •  Owner: Zion Market Research (ZMR)  •  Developed by Vipin",
        font=("Segoe UI", 8),
        fg="#64748b",
        bg="#f1f5f9",
        pady=4
    )
    footer_lbl.pack()

    def append_log(msg: str):
        log_text.insert(tk.END, msg + "\n")
        log_text.see(tk.END)

    def run_process():
        excel_path = excel_entry.get().strip()
        out_dir = output_entry.get().strip()
        source_attr = source_entry.get().strip()
        logo_file = logo_entry.get().strip()

        if not os.path.exists(excel_path):
            messagebox.showerror("Error", f"Excel file does not exist:\n{excel_path}")
            return

        start_btn.config(state="disabled")
        progress_bar["value"] = 0
        log_text.delete("1.0", tk.END)

        counts = {"success": 0, "review": 0, "failed": 0, "total": 0}

        def on_progress(idx, total, entry):
            progress_bar["maximum"] = total
            progress_bar["value"] = idx
            total_var.set(f"Total: {total}")
            if entry.get("revenue_chart_status") == "SUCCESS":
                counts["success"] += 1
                success_var.set(f"Markets Completed: {counts['success']}")
            elif entry.get("extraction_status") == "NEEDS REVIEW":
                counts["review"] += 1
                review_var.set(f"Needs Review: {counts['review']}")
            else:
                counts["failed"] += 1
                failed_var.set(f"Failed: {counts['failed']}")

        selected_opts = {
            "main": var_main.get(),
            "segment_overview": var_seg_overview.get(),
            "dro": var_dro.get(),
            "segment_pies": var_seg_pies.get(),
            "geography": var_geo.get(),
            "docx": var_docx.get()
        }

        def worker():
            engine = BulkMarketChartEngine(
                output_dir=out_dir,
                source_attribution=source_attr,
                logo_path=logo_file
            )
            res = engine.process_workbook(
                excel_path,
                progress_callback=on_progress,
                log_callback=append_log,
                selected_outputs=selected_opts
            )
            start_btn.config(state="normal")
            messagebox.showinfo(
                "Completed",
                f"Processing Finished!\nTotal Reports: {res['total']}\nMarkets Completed: {res['success']}\nNeeds Review: {res['review']}\nFailed: {res['failed']}"
            )

        t = threading.Thread(target=worker, daemon=True)
        t.start()

    start_btn.config(command=run_process)
    root.mainloop()


# ==========================================
# CLI ENTRY POINT
# ==========================================
def main():
    parser = argparse.ArgumentParser(description=f"ZMR Chart Automation Studio v{APP_VERSION} - Bulk Infographic & Chart Generator")
    parser.add_argument("--version", "-v", action="version", version=f"ZMR Chart Automation Studio v{APP_VERSION}")
    parser.add_argument("--input", "-i", type=str, help="Path to input Excel workbook (.xlsx or .xlsm)")
    parser.add_argument("--output", "-o", type=str, default="Market_Charts", help="Output directory for charts and logs (default: Market_Charts)")
    parser.add_argument("--source", "-s", type=str, default="Zion Market Research", help="Source attribution text (default: Zion Market Research)")
    parser.add_argument("--logo", "-l", type=str, default=None, help="Path to company logo image")
    parser.add_argument("--gui", "-g", action="store_true", help="Launch GUI interface")

    args = parser.parse_args()

    if args.gui or len(sys.argv) == 1:
        launch_gui(default_excel=args.input or "")
        return

    if not args.input:
        print("[!] Error: --input <path_to_excel> is required for CLI mode. Run with --gui or no arguments for GUI.")
        sys.exit(1)

    if not os.path.exists(args.input):
        print(f"[!] Error: Excel file not found: {args.input}")
        sys.exit(1)

    engine = BulkMarketChartEngine(
        output_dir=args.output,
        source_attribution=args.source,
        logo_path=args.logo
    )
    engine.process_workbook(args.input)


if __name__ == "__main__":
    main()
