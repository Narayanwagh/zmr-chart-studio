"""
excel_reader.py
Module for reading Excel workbooks (.xlsx, .xlsm), detecting hyperlinks,
extracting URLs, and identifying market names.
"""

import os
import re
from typing import List, Dict, Any, Optional, Tuple
import openpyxl


URL_HEADER_KEYWORDS = [
    "url", "link", "report link", "reportlink", "website", "source url", 
    "hyperlink", "href", "report_url", "report url", "page url", "web page"
]

MARKET_HEADER_KEYWORDS = [
    "market name", "market", "report name", "title", "keyword", 
    "report title", "report", "industry", "topic", "subject"
]

URL_REGEX = re.compile(r'https?://[^\s<>"\')]+', re.IGNORECASE)
FORMULA_HYPERLINK_REGEX = re.compile(r'=HYPERLINK\(\s*["\']([^"\']+)["\'](?:\s*,\s*["\']([^"\']*)["\'])?\s*\)', re.IGNORECASE)


def extract_url_from_cell(cell) -> Optional[str]:
    """Extract URL from openpyxl cell via hyperlink property, formula, or text."""
    if cell.hyperlink and cell.hyperlink.target:
        return cell.hyperlink.target.strip()
    
    val = cell.value
    if val is None:
        return None
    
    val_str = str(val).strip()
    
    # Check if formula: =HYPERLINK("http...", "text")
    if val_str.startswith("="):
        match = FORMULA_HYPERLINK_REGEX.search(val_str)
        if match:
            return match.group(1).strip()
    
    # Check if value itself contains URL
    match = URL_REGEX.search(val_str)
    if match:
        return match.group(0).strip()
        
    return None


def find_header_row_and_columns(sheet) -> Tuple[Optional[int], Dict[str, List[int]]]:
    """
    Search first 10 rows for header keywords to identify URL and Market columns.
    Returns (header_row_index_1_based, {'url': [col_indices], 'market': [col_indices]}).
    """
    detected_cols = {'url': [], 'market': []}
    best_header_row = None
    max_matches = 0
    
    # Inspect rows 1 to min(10, sheet.max_row)
    max_scan_row = min(10, sheet.max_row or 1)
    for r in range(1, max_scan_row + 1):
        row_url_cols = []
        row_mkt_cols = []
        for c in range(1, (sheet.max_column or 1) + 1):
            val = sheet.cell(row=r, column=c).value
            if not val:
                continue
            header_str = str(val).strip().lower()
            # Never treat a URL cell as a header cell
            if "http://" in header_str or "https://" in header_str or "www." in header_str:
                continue
            
            # Check for URL keyword
            if any(k == header_str or k in header_str for k in URL_HEADER_KEYWORDS):
                row_url_cols.append(c)
            # Check for Market keyword
            elif any(k == header_str or k in header_str for k in MARKET_HEADER_KEYWORDS):
                row_mkt_cols.append(c)
                
        matches = len(row_url_cols) + len(row_mkt_cols)
        if matches > max_matches:
            max_matches = matches
            best_header_row = r
            detected_cols['url'] = row_url_cols
            detected_cols['market'] = row_mkt_cols
            
    return best_header_row, detected_cols


class ExcelReader:
    def __init__(self, file_path: str):
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        self.file_path = file_path

    def read_reports(self, preferred_url_col: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Reads all visible worksheets and extracts unique report links and market names.
        Returns a list of dicts:
        [{
            'url': '...',
            'market_name': '...',
            'sheet_name': '...',
            'row': 123
        }, ...]
        """
        wb = openpyxl.load_workbook(self.file_path, data_only=False)
        all_reports: List[Dict[str, Any]] = []
        seen_urls = set()

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            # Skip hidden sheets if attribute is set
            if hasattr(ws, 'sheet_state') and ws.sheet_state != 'visible':
                continue

            header_row, detected = find_header_row_and_columns(ws)
            start_row = (header_row + 1) if header_row else 1
            max_row = ws.max_row or 0
            max_col = ws.max_column or 0

            url_cols = detected['url']
            market_cols = detected['market']

            if preferred_url_col is not None and preferred_url_col in url_cols:
                primary_url_col = preferred_url_col
            elif url_cols:
                primary_url_col = url_cols[0]
            else:
                primary_url_col = None

            primary_market_col = market_cols[0] if market_cols else None

            # Iterate through rows
            for r in range(start_row, max_row + 1):
                url = None
                market_name = ""

                # 1. Try identified primary URL column first
                if primary_url_col:
                    cell = ws.cell(row=r, column=primary_url_col)
                    url = extract_url_from_cell(cell)

                # 2. If not found, scan all cells in the row for a URL
                if not url:
                    for c in range(1, max_col + 1):
                        cell = ws.cell(row=r, column=c)
                        found_url = extract_url_from_cell(cell)
                        if found_url:
                            url = found_url
                            # If primary URL col wasn't known, now we found one
                            if not primary_url_col:
                                primary_url_col = c
                            break

                if not url:
                    continue

                # Clean URL
                url = url.strip()
                if not url.startswith("http://") and not url.startswith("https://"):
                    # Might be missing scheme
                    if url.startswith("www."):
                        url = "https://" + url
                    else:
                        continue

                # Deduplicate
                clean_url = url.split('#')[0].rstrip('/')
                if clean_url in seen_urls:
                    continue
                seen_urls.add(clean_url)

                # Extract Market Name from row if available (and ensure it's not a URL)
                if primary_market_col and primary_market_col != primary_url_col:
                    m_val = ws.cell(row=r, column=primary_market_col).value
                    if m_val:
                        val_str = str(m_val).strip()
                        # If this value looks like a URL, do not treat it as a market name
                        if not any(k in val_str.lower() for k in ["http://", "https://", "www.", ".com", "/report/"]):
                            market_name = val_str

                # If no market name yet, check other cells that are NOT URLs
                if not market_name:
                    for c in range(1, max_col + 1):
                        if c == primary_url_col:
                            continue
                        cell = ws.cell(row=r, column=c)
                        if cell.value and not extract_url_from_cell(cell):
                            text = str(cell.value).strip()
                            # Ensure it's not a URL and not pure numbers/dates
                            if (len(text) > 3 and 
                                not text.replace('.', '').isdigit() and 
                                not any(k in text.lower() for k in ["http://", "https://", "www.", ".com", "/report/"])):
                                market_name = text
                                break

                all_reports.append({
                    "url": url,
                    "market_name": market_name,
                    "sheet_name": sheet_name,
                    "row": r
                })

        wb.close()
        return all_reports
