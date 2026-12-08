"""
file_manager.py
Module for managing directory creation, safe filenames, three PNG image storage paths,
and the master Processing_Log.csv.
"""

import os
import re
import csv
from typing import Dict, Any, List, Optional, Tuple


LOG_COLUMNS = [
    "Serial Number",
    "Market Name",
    "Original Report URL",
    "Base Year",
    "Base Year Value",
    "Forecast Year",
    "Forecast Year Value",
    "CAGR",
    "CAGR Period",
    "Currency and Unit",
    "Intermediate Data Source (Reported / Estimated)",
    "Implied CAGR",
    "CAGR Discrepancy",
    "Extraction Status",
    "Revenue Chart Status",
    "Segmentation Infographic Status",
    "DRO Infographic Status",
    "Revenue Chart Path",
    "Segmentation Image Path",
    "DRO Image Path",
    "Error Message"
]


def sanitize_filename(name: str) -> str:
    """Removes or replaces characters not allowed in file/folder names."""
    if not name:
        return "Unknown_Market"
    # Replace illegal characters: \ / : * ? " < > |
    sanitized = re.sub(r'[\\/*?:"<>|]', '_', name).strip()
    sanitized = re.sub(r'[\s_]+', ' ', sanitized).strip()
    return sanitized if sanitized else "Unknown_Market"


def to_slug(name: str) -> str:
    """Converts a market or segment name to lowercase hyphenated slug (e.g. led-driver-market)."""
    if not name:
        return "unknown-market"
    s = name.lower().strip()
    s = re.sub(r'[^a-z0-9]+', '-', s)
    return s.strip('-') or "unknown-market"


class FileManager:
    def __init__(self, base_output_dir: str = "Market_Charts"):
        self.base_output_dir = os.path.abspath(base_output_dir)
        os.makedirs(self.base_output_dir, exist_ok=True)
        self.log_path = os.path.join(self.base_output_dir, "Processing_Log.csv")
        self.seen_names = {}
        self._init_log()

    def _init_log(self):
        """Initializes master CSV log with standard header if it doesn't exist."""
        if not os.path.exists(self.log_path):
            with open(self.log_path, mode="w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(LOG_COLUMNS)

    def prepare_market_folder(self, market_name: str) -> str:
        """
        Creates an isolated folder for the market.
        If a duplicate market name occurs, adds suffix (2), (3) etc.
        Returns the absolute path to the market directory.
        """
        clean_name = sanitize_filename(market_name)
        folder_path = os.path.join(self.base_output_dir, clean_name)

        if os.path.exists(folder_path):
            count = self.seen_names.get(clean_name, 1) + 1
            self.seen_names[clean_name] = count
            unique_name = f"{clean_name} ({count})"
            folder_path = os.path.join(self.base_output_dir, unique_name)
        else:
            self.seen_names[clean_name] = 1

        os.makedirs(folder_path, exist_ok=True)
        return folder_path

    def get_market_image_paths(self, market_folder: str, market_name: str) -> Tuple[str, str, str]:
        """
        Returns lowercase slugged destination paths inside the market folder:
        1. [market-slug]-size.png (Revenue Chart)
        2. [market-slug]-segment.png (Segmentation Overview)
        3. [market-slug]-dros.png (Drivers, Restraints, Opportunities)
        """
        slug = to_slug(os.path.basename(market_folder))
        chart_path = os.path.join(market_folder, f"{slug}-size.png")
        segment_path = os.path.join(market_folder, f"{slug}-segment.png")
        dro_path = os.path.join(market_folder, f"{slug}-dros.png")
        return chart_path, segment_path, dro_path

    def append_log_entry(self, entry: Dict[str, Any]):
        """Appends a single structured entry to Processing_Log.csv."""
        cagr_val = entry.get("cagr")
        cagr_str = f"{cagr_val}%" if cagr_val is not None else ""

        implied_val = entry.get("implied_cagr")
        implied_str = f"{implied_val}%" if implied_val is not None else ""

        diff_val = entry.get("cagr_discrepancy")
        diff_str = f"{diff_val}%" if diff_val is not None else ""

        row = [
            entry.get("serial_number", ""),
            entry.get("market_name", ""),
            entry.get("url", ""),
            entry.get("base_year", ""),
            entry.get("base_value", ""),
            entry.get("forecast_year", ""),
            entry.get("forecast_value", ""),
            cagr_str,
            entry.get("cagr_period", ""),
            f"{entry.get('currency', '')} {entry.get('unit', '')}".strip(),
            entry.get("intermediate_source", "Estimated"),
            implied_str,
            diff_str,
            entry.get("extraction_status", ""),
            entry.get("revenue_chart_status", ""),
            entry.get("segment_status", ""),
            entry.get("dro_status", ""),
            entry.get("revenue_chart_path", ""),
            entry.get("segment_path", ""),
            entry.get("dro_path", ""),
            entry.get("error_message", "")
        ]

        with open(self.log_path, mode="a", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(row)
