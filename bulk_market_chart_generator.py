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
from file_manager import FileManager


APP_VERSION = "1.1.1"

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

    def process_workbook(
        self,
        excel_path: str,
        progress_callback: Optional[Callable[[int, int, Dict[str, Any]], None]] = None,
        log_callback: Optional[Callable[[str], None]] = None
    ) -> Dict[str, int]:
        """
        Sequentially processes all report links from the given Excel workbook,
        generating 3 PNG files per market report.
        """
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
                try:
                    self.chart_generator.generate_chart(timeline_data, chart_path)
                    entry["revenue_chart_status"] = "SUCCESS"
                    entry["revenue_chart_path"] = chart_path
                except Exception as ex_chart:
                    entry["revenue_chart_status"] = f"FAILED: {str(ex_chart)}"
                    log(f"    [!] Error generating revenue chart: {str(ex_chart)}")

                # Output 2: Segmentation Infographic ([Market Name]-segment.png)
                try:
                    self.segment_generator.generate_infographic(timeline_data, segment_path)
                    entry["segment_status"] = "SUCCESS"
                    entry["segment_path"] = segment_path
                except Exception as ex_seg:
                    entry["segment_status"] = f"FAILED: {str(ex_seg)}"
                    log(f"    [!] Error generating segmentation infographic: {str(ex_seg)}")

                # Output 3: DRO Infographic ([Market Name]-DROs.png)
                try:
                    self.dro_generator.generate_infographic(timeline_data, dro_path)
                    entry["dro_status"] = "SUCCESS"
                    entry["dro_path"] = dro_path
                except Exception as ex_dro:
                    entry["dro_status"] = f"FAILED: {str(ex_dro)}"
                    log(f"    [!] Error generating DRO infographic: {str(ex_dro)}")

                # Check overall success
                if entry["revenue_chart_status"] == "SUCCESS" and entry["segment_status"] == "SUCCESS" and entry["dro_status"] == "SUCCESS":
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

    root = tk.Tk()
    root.title(f"ZMR Chart Automation Studio v{APP_VERSION} - ZMR & Vipin")
    root.geometry("860x700")
    root.minsize(720, 580)

    # Set Window Icon
    icon_path = os.path.join(os.path.dirname(__file__), "assets", "app_icon.ico")
    if os.path.exists(icon_path):
        try:
            root.iconbitmap(icon_path)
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
        text=f"ZION MARKET RESEARCH — CHART & INFOGRAPHIC STUDIO (v{APP_VERSION})",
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

    main_frame = tk.Frame(root, bg="#f1f5f9", padx=16, pady=8)
    main_frame.pack(fill="both", expand=True)

    # Configuration Frame
    inputs_frame = tk.LabelFrame(main_frame, text=" Configuration & Workbook Input ", font=("Segoe UI", 9, "bold"), bg="#ffffff", padx=12, pady=8)
    inputs_frame.pack(fill="x", pady=4)

    # Auto-detect Desktop file if not passed
    desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
    candidate_files = [
        os.path.join(desktop_dir, "ZMR_IMAGE_AUTO.xlsx"),
        os.path.join(desktop_dir, "ZMR_IMAGE_AUTO.xlsm"),
        os.path.join(desktop_dir, "zionmarketresearch.xlsx"),
        os.path.join(desktop_dir, "zionmarketresearch.xlsm")
    ]
    detected_excel = default_excel
    if not detected_excel:
        for cand in candidate_files:
            if os.path.exists(cand):
                detected_excel = cand
                break
    if not detected_excel:
        detected_excel = os.path.join(desktop_dir, "ZMR_IMAGE_AUTO.xlsx")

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
    default_out = os.path.abspath("Market_Charts")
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

    # Start button
    start_btn = tk.Button(
        action_frame,
        text="START 3-PNG GENERATION",
        font=("Segoe UI", 10, "bold"),
        bg="#1d4ed8",
        fg="#ffffff",
        padx=16,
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

        def worker():
            engine = BulkMarketChartEngine(
                output_dir=out_dir,
                source_attribution=source_attr,
                logo_path=logo_file
            )
            res = engine.process_workbook(
                excel_path,
                progress_callback=on_progress,
                log_callback=append_log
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
    parser = argparse.ArgumentParser(description=f"ZMR Chart Automation Studio v{APP_VERSION} - Bulk 3-PNG Infographic & Chart Generator")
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
