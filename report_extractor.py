"""
report_extractor.py
Module for fetching report content from web URLs (via Requests/Playwright)
and PDF files (via PyMuPDF).
"""

import os
import re
import time
import tempfile
from typing import Dict, Any, Optional, List
import requests
from bs4 import BeautifulSoup
import pymupdf as fitz

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.google.com/"
}


class ReportExtractor:
    def __init__(self, timeout: int = 20, max_retries: int = 2):
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def extract(self, url: str) -> Dict[str, Any]:
        """
        Extracts content from a URL (HTML or PDF).
        Returns a dict:
        {
            "success": bool,
            "url": str,
            "final_url": str,
            "content_type": str, # 'html' or 'pdf'
            "title": str,
            "text": str,
            "paragraphs": List[str],
            "tables": List[List[List[str]]],
            "pages": List[str], # for PDF
            "error": Optional[str]
        }
        """
        result = {
            "success": False,
            "url": url,
            "final_url": url,
            "content_type": "unknown",
            "title": "",
            "text": "",
            "paragraphs": [],
            "tables": [],
            "pages": [],
            "error": None
        }

        # Step 1: Attempt standard HTTP request with retries
        response = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
                if response.status_code == 200:
                    break
                elif response.status_code in (403, 429) and attempt < self.max_retries:
                    time.sleep(2 * (attempt + 1))
            except Exception as ex:
                if attempt == self.max_retries:
                    result["error"] = f"Network connection failed: {str(ex)}"
                    return result
                time.sleep(1)

        if not response or response.status_code != 200:
            status = response.status_code if response else "No response"
            # If access denied or 403, note clearly
            result["error"] = f"HTTP {status}: Access restricted or report unavailable."
            return result

        result["final_url"] = response.url
        content_type_header = response.headers.get("Content-Type", "").lower()

        # Step 2: Handle PDF files
        if "application/pdf" in content_type_header or response.url.lower().endswith(".pdf"):
            return self._extract_pdf(response.content, result)

        # Step 3: Handle HTML response
        html_content = response.text
        html_result = self._extract_html(html_content, result)

        # Step 4: If HTML extraction yielded very thin text or indicates heavy client-side rendering
        if len(html_result["text"].strip()) < 200:
            # Fall back to Playwright headless rendering
            try:
                rendered_html = self._fetch_with_playwright(url)
                if rendered_html:
                    return self._extract_html(rendered_html, result)
            except Exception as pw_err:
                # If playwright fails or is not needed, keep html_result
                pass

        return html_result

    def _extract_pdf(self, pdf_bytes: bytes, result: Dict[str, Any]) -> Dict[str, Any]:
        """Parse PDF document with PyMuPDF."""
        result["content_type"] = "pdf"
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            pages_text = []
            full_text_list = []
            
            # Extract document title if present
            meta = doc.metadata or {}
            result["title"] = meta.get("title", "") or ""

            for i, page in enumerate(doc):
                p_text = page.get_text("text")
                pages_text.append(p_text)
                full_text_list.append(f"[Page {i+1}]\n" + p_text)

            result["pages"] = pages_text
            result["text"] = "\n\n".join(full_text_list)
            # Break text into paragraphs
            result["paragraphs"] = [p.strip() for p in result["text"].split("\n\n") if len(p.strip()) > 20]
            result["success"] = True
            doc.close()
        except Exception as e:
            result["error"] = f"Failed to parse PDF document: {str(e)}"
        return result

    def _extract_html(self, html_content: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """Parse HTML document with BeautifulSoup."""
        result["content_type"] = "html"
        try:
            soup = BeautifulSoup(html_content, "lxml")

            # Extract title
            title_tag = soup.find("h1") or soup.find("title")
            if title_tag:
                result["title"] = title_tag.get_text(strip=True)

            # Remove scripts, styles, navigation, footer boilerplate
            for tag in soup(["script", "style", "noscript", "svg", "nav", "footer"]):
                tag.decompose()

            # Extract paragraphs
            paragraphs = []
            for p in soup.find_all(["p", "div", "li"]):
                # Use separator=' ' so <strong>USD 10 Bn</strong>2034 doesn't merge words
                text = p.get_text(separator=" ", strip=True)
                # Keep meaningful paragraphs
                if len(text) > 30 and ("market" in text.lower() or "cagr" in text.lower() or "forecast" in text.lower()):
                    if text not in paragraphs:
                        paragraphs.append(text)

            # Extract table contents
            tables_data = []
            for table in soup.find_all("table"):
                t_rows = []
                for tr in table.find_all("tr"):
                    row_cells = [td.get_text(separator=" ", strip=True) for td in tr.find_all(["th", "td"])]
                    if row_cells:
                        t_rows.append(row_cells)
                if t_rows:
                    tables_data.append(t_rows)

            result["paragraphs"] = paragraphs
            result["tables"] = tables_data
            result["text"] = soup.get_text(separator="\n", strip=True)
            result["html"] = html_content
            result["success"] = True
        except Exception as e:
            result["error"] = f"Failed to parse HTML document: {str(e)}"

        return result

    def _fetch_with_playwright(self, url: str) -> Optional[str]:
        """Fallback to Playwright headless browser for dynamic JS pages."""
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(user_agent=DEFAULT_HEADERS["User-Agent"])
                page = context.new_page()
                page.goto(url, wait_until="networkidle", timeout=self.timeout * 1000)
                content = page.content()
                browser.close()
                return content
        except Exception:
            return None
