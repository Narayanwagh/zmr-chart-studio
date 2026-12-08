"""
market_data_parser.py
Module for parsing market research report text and tables to accurately extract
market name, base year, base value, forecast year, forecast value, CAGR,
CAGR period, currency, unit, intermediate annual figures, key players,
segmentation categories, regional analysis, and Drivers, Restraints & Opportunities (DROs).
"""

import re
from typing import Dict, Any, Optional, List, Tuple
from bs4 import BeautifulSoup


def clean_market_name(raw_name: str) -> str:
    """Cleans suffixes like 'Market Size, Share, Forecast 2034' to isolate market name."""
    if not raw_name:
        return ""
    name = raw_name.strip()
    
    # If raw_name is a URL, derive clean market name from slug
    if any(k in name.lower() for k in ["http://", "https://", "www.", ".com", "/report/"]):
        slug = name.rstrip('/').split('/')[-1]
        slug = re.sub(r'-market$', '', slug, flags=re.IGNORECASE)
        words = [w.capitalize() for w in slug.split('-') if w]
        return ' '.join(words) + ' Market'

    # Remove Zion / Facts & Factors branding
    name = re.sub(r'\s*\|\s*(?:Zion|Facts\s*(?:&|and)\s*Factors|FnF).*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*-\s*(?:Zion|Facts\s*(?:&|and)\s*Factors|FnF).*$', '', name, flags=re.IGNORECASE)

    # Cut off at 'Size, Share...' or 'Market Size...'
    name = re.sub(r'\s*[:-]?\s*(?:Market\s+)?Size,?\s*Share.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*[:-]?\s*Size,?\s*Share.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*[:-]?\s*Market\s+Size.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*[:-]?\s*(?:Industry\s+)?(?:Overview|Trends)?,?\s*(?:and\s*)?Forecast.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*[:-]?\s*Report\s*\d{4}.*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*\d{4}\s*[-–]\s*\d{4}.*$', '', name)
    name = re.sub(r'\s*(?:Forecast\s*)?\d{4}.*$', '', name, flags=re.IGNORECASE)

    name = re.sub(r'[\s:,-]+$', '', name).strip()
    
    if name and not name.lower().endswith("market"):
        name += " Market"

    return name


def normalize_number(num_str: str) -> float:
    """Converts string like '1,155.21' or '2.99' to float."""
    clean = num_str.replace(',', '').strip()
    return float(clean)


class MarketDataParser:
    def __init__(self):
        # Regex for values: e.g. USD 2.99 billion, $1,155.21 million, 10.89 Billion USD
        self.val_regex = re.compile(
            r'(?:(?P<curr>USD|\$|EUR|€|GBP|£|INR|₹)\s*)?'
            r'(?P<num>\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)'
            r'\s*(?P<unit>billion|bn|million|mn|trillion|tn)\b'
            r'(?:\s*(?P<curr_after>USD|EUR|GBP|INR))?',
            re.IGNORECASE
        )

        # Regex for CAGR percentage: e.g. 15.09%, 7.52 %, CAGR of 15.09%
        self.cagr_regex = re.compile(
            r'(?:CAGR\s*(?:of|is|at|roughly|around|approximately)?\s*[:\s]*)?'
            r'(?P<pct>\d{1,2}(?:\.\d{1,2})?)\s*%',
            re.IGNORECASE
        )

        # Regex for period: e.g. 2026-2034, 2026 to 2034, between 2026 and 2034
        self.period_regex = re.compile(
            r'(?:between\s+)?(?P<start>20\d\d)\s*(?:-|–|—|to|and)\s*(?P<end>20\d\d)',
            re.IGNORECASE
        )

    def parse(self, extracted_content: Dict[str, Any], hint_market_name: str = "") -> Dict[str, Any]:
        """
        Parses extracted content and returns standardized dictionary of statistics.
        """
        data = {
            "market_name": "",
            "base_year": None,
            "base_value": None,
            "forecast_year": None,
            "forecast_value": None,
            "cagr": None,
            "cagr_period": "",
            "currency": "USD",
            "unit": "Billion",
            "display_unit": "Bn",
            "annual_values": {},
            "intermediate_source": "Estimated",
            "evidence": "",
            "source_location": "",
            "status": "NEEDS REVIEW",
            "review_reasons": [],
            # New infographic fields
            "key_players": [],
            "segmentations": {},      # {Category: [subsegments...]}
            "regions": ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East & Africa"],
            "regional_data": {},      # {region: value/percent} if reported
            "largest_subsegments": {}, # {Category: subsegment_name}
            "largest_region": "",
            "fastest_region": "",
            "drivers": [],
            "restraints": [],
            "opportunities": []
        }

        # 1. Resolve Market Name
        title = extracted_content.get("title", "")
        cleaned_title = clean_market_name(title)
        
        valid_hint = (
            hint_market_name and 
            len(hint_market_name.strip()) > 3 and 
            not any(k in hint_market_name.lower() for k in ["http://", "https://", "www.", ".com", "/report/"])
        )

        if valid_hint:
            data["market_name"] = clean_market_name(hint_market_name.strip())
        elif cleaned_title:
            data["market_name"] = cleaned_title
        else:
            url = extracted_content.get("url", "")
            data["market_name"] = clean_market_name(url)

        if data["market_name"] and not data["market_name"].lower().endswith("market"):
            data["market_name"] += " Market"

        paragraphs = extracted_content.get("paragraphs", [])
        tables = extracted_content.get("tables", [])
        html_content = extracted_content.get("html", "")
        soup = BeautifulSoup(html_content, "lxml") if html_content else None

        # 2. Parse Core Statistics from Tables & Narrative
        self._parse_from_tables(tables, data)
        self._parse_from_paragraphs(paragraphs, data)
        self._find_annual_values(tables, paragraphs, data)

        # 3. Parse Key Players
        self._parse_key_players(soup, tables, paragraphs, data)

        # 4. Parse Market Segmentation Categories
        self._parse_segmentations(soup, data)

        # 5. Parse Regional Analysis & Regional Data
        self._parse_regions(soup, paragraphs, data)
        self._detect_largest_subsegments(paragraphs, data)

        # 6. Parse Drivers, Restraints, Opportunities (DROs)
        self._parse_dros(soup, paragraphs, data)

        # 7. Validation
        self._validate(data)

        return data

    def _parse_from_tables(self, tables: List[List[List[str]]], data: Dict[str, Any]):
        """Inspects table structures for Base Year, Forecast Year, Base Value, Forecast Value, CAGR."""
        for table in tables:
            for row in table:
                if len(row) < 2:
                    continue

                for i in range(len(row) - 1):
                    cell_label = row[i]
                    cell_val = row[i+1]

                    # Base Year & Size (exclude 'projected' or 'forecast' labels)
                    if "projected" not in cell_label.lower() and "forecast" not in cell_label.lower():
                        m_base = re.search(r'market\s+size\s+(?:in\s+)?(20\d\d)', cell_label, re.IGNORECASE)
                        if m_base:
                            data["base_year"] = int(m_base.group(1))
                            num_m = self.val_regex.search(cell_val)
                            if num_m:
                                data["base_value"] = normalize_number(num_m.group("num"))
                                data["unit"] = self._normalize_unit(num_m.group("unit"))
                                if num_m.group("curr"):
                                    data["currency"] = self._normalize_curr(num_m.group("curr"))
                                if not data["evidence"]:
                                    data["evidence"] = f"{cell_label}: {cell_val}"
                                    data["source_location"] = "Summary Table"

                    # Forecast Year & Forecast Size
                    m_fc = re.search(r'(?:market\s+forecast|projected\s+market\s+size)\s+(?:in\s+)?(20\d\d)', cell_label, re.IGNORECASE)
                    if m_fc:
                        data["forecast_year"] = int(m_fc.group(1))
                        num_m = self.val_regex.search(cell_val)
                        if num_m:
                            data["forecast_value"] = normalize_number(num_m.group("num"))
                            data["unit"] = self._normalize_unit(num_m.group("unit"))
                            if num_m.group("curr"):
                                data["currency"] = self._normalize_curr(num_m.group("curr"))

                    # CAGR
                    if "cagr" in cell_label.lower() or "growth rate" in cell_label.lower():
                        cagr_m = self.cagr_regex.search(cell_val)
                        if cagr_m and data["cagr"] is None:
                            data["cagr"] = float(cagr_m.group("pct"))

    def _parse_from_paragraphs(self, paragraphs: List[str], data: Dict[str, Any]):
        """Inspects narrative sentences with high precision regex."""
        for p in paragraphs:
            p_clean = " ".join(p.split())
            p_lower = p_clean.lower()

            if "cagr" in p_lower and ("billion" in p_lower or "million" in p_lower):
                base_match = re.search(
                    r'(?:valued\s+at|worth|estimated\s+at|size\s+was)\s*(?:approximately|around|roughly|about)?\s*'
                    r'(?:(?P<curr>USD|\$|EUR|€|GBP|£|INR|₹)\s*)?'
                    r'(?P<num>\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)'
                    r'\s*(?P<unit>billion|bn|million|mn|trillion|tn)'
                    r'\s*(?:USD|EUR|GBP|INR)?\s*in\s*(?P<year>20\d\d)',
                    p_clean, re.IGNORECASE
                )
                
                fc_match = re.search(
                    r'(?:projected\s+to\s+reach|predicted\s+to\s+grow\s+to|expected\s+to\s+reach|grow\s+to)\s*(?:around|approximately|roughly|about)?\s*'
                    r'(?:(?P<curr>USD|\$|EUR|€|GBP|£|INR|₹)\s*)?'
                    r'(?P<num>\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)'
                    r'\s*(?P<unit>billion|bn|million|mn|trillion|tn)'
                    r'\s*(?:USD|EUR|GBP|INR)?\s*(?:by\s+the\s+end\s+of|by|in)\s*(?P<year>20\d\d)',
                    p_clean, re.IGNORECASE
                )

                cagr_match = re.search(
                    r'(?:compound\s+annual\s+growth\s+rate|cagr)\s*(?:\([^)]*\))?\s*(?:of|is|at|roughly|around|approximately)?\s*'
                    r'(?P<pct>\d{1,2}(?:\.\d{1,2})?)\s*%',
                    p_clean, re.IGNORECASE
                )

                period_match = self.period_regex.search(p_clean)

                if base_match:
                    if not data["base_year"]:
                        data["base_year"] = int(base_match.group("year"))
                    if not data["base_value"]:
                        data["base_value"] = normalize_number(base_match.group("num"))
                        data["unit"] = self._normalize_unit(base_match.group("unit"))
                        if base_match.group("curr"):
                            data["currency"] = self._normalize_curr(base_match.group("curr"))
                    if not data["evidence"]:
                        data["evidence"] = p_clean
                        data["source_location"] = "Executive Overview Paragraph"

                if fc_match:
                    if not data["forecast_year"]:
                        data["forecast_year"] = int(fc_match.group("year"))
                    if not data["forecast_value"]:
                        data["forecast_value"] = normalize_number(fc_match.group("num"))
                        data["unit"] = self._normalize_unit(fc_match.group("unit"))
                        if fc_match.group("curr"):
                            data["currency"] = self._normalize_curr(fc_match.group("curr"))

                if cagr_match and data["cagr"] is None:
                    data["cagr"] = float(cagr_match.group("pct"))

                if period_match and not data["cagr_period"]:
                    data["cagr_period"] = f"{period_match.group('start')}–{period_match.group('end')}"

                if data["base_year"] and data["forecast_year"] and data["base_value"] and data["forecast_value"] and data["cagr"] is not None:
                    break

        if not data["cagr_period"] and data["base_year"] and data["forecast_year"]:
            data["cagr_period"] = f"{data['base_year'] + 1}–{data['forecast_year']}"

    def _find_annual_values(self, tables: List[List[List[str]]], paragraphs: List[str], data: Dict[str, Any]):
        """Checks if intermediate annual market figures are published in report."""
        if not (data["base_year"] and data["forecast_year"]):
            return

        expected_years = set(range(data["base_year"], data["forecast_year"] + 1))
        found_years = {}

        for table in tables:
            for row in table:
                for i in range(len(row) - 1):
                    cell = row[i].strip()
                    val_cell = row[i+1].strip()
                    if cell.isdigit() and int(cell) in expected_years:
                        y = int(cell)
                        vm = self.val_regex.search(val_cell)
                        if vm:
                            found_years[y] = normalize_number(vm.group("num"))

        if len(found_years) >= len(expected_years) - 1 and len(expected_years) > 2:
            data["annual_values"] = found_years
            data["intermediate_source"] = "Reported"
        else:
            data["intermediate_source"] = "Estimated"

    def _parse_key_players(self, soup: Optional[BeautifulSoup], tables: List[List[List[str]]], paragraphs: List[str], data: Dict[str, Any]):
        """Extracts key companies from report tables or text."""
        # 1. Check HTML table rows
        if soup:
            for tr in soup.find_all("tr"):
                row_text = tr.get_text(separator=" ", strip=True)
                if any(k in row_text.lower() for k in ["key companies covered", "key players", "key market players"]):
                    clean = re.sub(r'^(?:report\s+attributes\s*)?(?:key\s+(?:companies|players|market\s+players)\s*(?:covered)?\s*[:\s]*)', '', row_text, flags=re.IGNORECASE).strip()
                    parts = [p.strip().rstrip('.') for p in re.split(r'[,;]\s*(?:and\s+)?|\s+and\s+', clean) if p.strip()]
                    # Filter out short fragments
                    players = [p for p in parts if len(p) > 2 and not p.lower().startswith("and others")]
                    if players:
                        data["key_players"] = players
                        return

        # 2. Check plain text tables
        for table in tables:
            for row in table:
                row_str = " ".join(row)
                if any(k in row_str.lower() for k in ["key companies", "key players"]):
                    for cell in row:
                        if len(cell) > 30 and "," in cell:
                            clean = re.sub(r'^(?:key\s+(?:companies|players)\s*(?:covered)?\s*[:\s]*)', '', cell, flags=re.IGNORECASE).strip()
                            parts = [p.strip().rstrip('.') for p in clean.split(',') if p.strip()]
                            players = [p for p in parts if len(p) > 2 and not p.lower().startswith("and others")]
                            if players:
                                data["key_players"] = players
                                return

        # 3. Check paragraphs
        for p in paragraphs:
            if "operating in the" in p.lower() and ("include" in p.lower() or "players" in p.lower()):
                m = re.search(r'(?:operating in the [^.]+? include|key players [^.]+? include)\s*([^.]+)', p, re.IGNORECASE)
                if m:
                    parts = [x.strip().rstrip('.') for x in re.split(r'[,;]\s*(?:and\s+)?|\s+and\s+', m.group(1)) if len(x.strip()) > 2]
                    players = [x for x in parts if not x.lower().startswith("and others")]
                    if len(players) >= 2:
                        data["key_players"] = players
                        return

    def _parse_segmentations(self, soup: Optional[BeautifulSoup], data: Dict[str, Any]):
        """Extracts dynamic segmentation categories and subsegments from report."""
        segments = {}
        if not soup:
            return

        # Method A: Look for 'segmented as follows' block
        for tag in soup.find_all(['h2', 'h3', 'h4', 'p', 'strong']):
            txt = tag.get_text(strip=True).lower()
            if "segmented as follows" in txt or "market is segmented" in txt:
                curr = tag.find_next_sibling()
                current_cat = None
                while curr:
                    if curr.name in ['h2', 'h3']:
                        break
                    c_txt = curr.get_text(strip=True)
                    if curr.name == 'p' and c_txt.lower().startswith('by '):
                        current_cat = c_txt.strip()
                        if current_cat not in segments:
                            segments[current_cat] = []
                    elif curr.name in ['ul', 'ol'] and current_cat:
                        items = [li.get_text(strip=True) for li in curr.find_all('li')]
                        if items:
                            segments[current_cat] = items
                    curr = curr.find_next_sibling()
                break

        # Method B: Parse H2 tag: e.g. "By Component (...), By Application (...)"
        h2 = soup.find('h2')
        if h2:
            h2_text = h2.get_text(strip=True)
            parts = re.split(r'(?:,\s*|\s+)By\s+', h2_text, flags=re.IGNORECASE)
            for part in parts[1:]:
                m = re.match(r'([^()]+?)\s*\(([^)]+)\)', part)
                if m:
                    cat = 'By ' + m.group(1).strip()
                    subs = [s.strip().rstrip('.') for s in re.split(r',\s*(?:and\s+)?|\s+and\s+', m.group(2)) if s.strip()]
                    if cat not in segments or not segments[cat]:
                        segments[cat] = subs

        # Clean categories: omit 'By Region' from segment cards, normalize capitalization & typos
        clean_segs = {}
        for k, v in segments.items():
            if "region" in k.lower():
                continue
            cat_raw = k if k.lower().startswith("by ") else f"By {k}"
            cat_name = self._clean_segment_label(cat_raw)
            if v:
                cleaned_subs = [self._clean_segment_label(sub) for sub in v[:6] if sub.strip()]
                if cleaned_subs:
                    clean_segs[cat_name] = cleaned_subs

        data["segmentations"] = clean_segs

    def _clean_segment_label(self, text: str) -> str:
        """Normalizes spacing, fixes common typo merges, and capitalizes 1st letter of each word."""
        if not text:
            return ""
        # Separate camelCase-merged words (e.g. 'ServicesIntegration' -> 'Services Integration')
        t = re.sub(r'([a-z])([A-Z])', r'\1 \2', text.strip())
        # Fix missing space after comma or slash
        t = re.sub(r',([^\s])', r', \1', t)
        # Collapse extra spaces & strip trailing punctuation
        t = re.sub(r'\s+', ' ', t).strip(' .,:;-')

        # Common typo fixes
        typo_map = {
            "technolgy": "Technology", "tehcnology": "Technology",
            "applicaton": "Application", "appliation": "Application",
            "componet": "Component", "compnent": "Component",
            "indutrial": "Industrial", "industiral": "Industrial",
            "residentail": "Residential", "commerical": "Commercial",
            "automtive": "Automotive", "manufacuring": "Manufacturing",
            "softwre": "Software", "hardwre": "Hardware",
            "servies": "Services", "servcies": "Services",
            "otehrs": "Others", "othres": "Others"
        }

        small_words = {"and", "or", "of", "in", "for", "to", "with", "by", "on", "at", "the", "a", "an"}
        words = t.split(" ")
        result = []
        for idx, w in enumerate(words):
            w_low = w.lower()
            if w_low in typo_map:
                result.append(typo_map[w_low])
            elif w.isupper() and len(w) >= 2:
                # Preserve acronyms like LED, IC, AI, IT, IoT, SME, B2B, 3D, 5G
                result.append(w)
            elif idx > 0 and w_low in small_words:
                result.append(w_low)
            else:
                # Handle hyphenated words like End-User or On-Premises
                if "-" in w:
                    parts = [p[:1].upper() + p[1:] if p else "" for p in w.split("-")]
                    result.append("-".join(parts))
                else:
                    result.append(w[:1].upper() + w[1:])
        return " ".join(result)

    def _parse_regions(self, soup: Optional[BeautifulSoup], paragraphs: List[str], data: Dict[str, Any]):
        """Extracts regional coverage and any real reported regional numerical shares."""
        # Standard default regions
        standard_regions = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East & Africa"]
        data["regions"] = standard_regions

        # Search for real reported regional market shares or revenues
        # e.g. "Asia Pacific leads the global AI-enabled railway market and held 42% share"
        regional_shares = {}
        for p in paragraphs:
            for reg in standard_regions:
                reg_query = reg.split()[0]
                if reg_query.lower() in p.lower():
                    m = re.search(rf'{reg_query}[^\.\n]*?(?:accounted for|held|captured|share of|revenue of)\s*around\s*(\d{{1,2}}(?:\.\d+)?)\s*%', p, re.IGNORECASE)
                    if m:
                        regional_shares[reg] = float(m.group(1))

        # Only retain if we found credible numbers
        if len(regional_shares) >= 2:
            data["regional_data"] = regional_shares
        else:
            data["regional_data"] = {}

        # Detect Largest and Fastest-Growing Region from report text
        reg_keywords = [
            ("North America", ["north america", "u.s.", "united states"]),
            ("Europe", ["europe", "germany", "u.k.", "united kingdom"]),
            ("Asia Pacific", ["asia pacific", "asia-pacific", "apac", "china", "india", "japan"]),
            ("Latin America", ["latin america", "south america", "brazil"]),
            ("Middle East & Africa", ["middle east", "africa", "mea", "gcc"])
        ]
        largest_kw = ["dominate", "dominated", "largest", "leading", "leads", "highest", "major share", "held the"]
        fastest_kw = ["fastest", "fastest-growing", "fastest growing", "rapid growth", "highest cagr"]

        for p in paragraphs:
            pl = p.lower()
            if not data["largest_region"] and any(lk in pl for lk in largest_kw):
                for reg_name, aliases in reg_keywords:
                    if any(al in pl for al in aliases) and ("region" in pl or "market" in pl or "share" in pl):
                        data["largest_region"] = reg_name
                        break
            if not data["fastest_region"] and any(fk in pl for fk in fastest_kw):
                for reg_name, aliases in reg_keywords:
                    if any(al in pl for al in aliases) and ("region" in pl or "market" in pl or "cagr" in pl or "grow" in pl):
                        data["fastest_region"] = reg_name
                        break

    def _detect_largest_subsegments(self, paragraphs: List[str], data: Dict[str, Any]):
        """Identifies which subsegment in each category is reported as largest/dominant."""
        segments = data.get("segmentations", {})
        dom_kw = ["dominate", "dominated", "largest", "leading", "leads", "highest", "major share", "most dominant"]
        for cat, subs in segments.items():
            if not subs:
                continue
            found = ""
            for p in paragraphs:
                pl = p.lower()
                if any(dk in pl for dk in dom_kw):
                    for sub in subs:
                        if sub.lower() in pl:
                            found = sub
                            break
                if found:
                    break
            data["largest_subsegments"][cat] = found or subs[0]

    def _parse_dros(self, soup: Optional[BeautifulSoup], paragraphs: List[str], data: Dict[str, Any]):
        """Extracts Drivers, Restraints, and Opportunities directly from report."""
        drivers, restraints, opportunities = [], [], []

        if soup:
            section_map = {
                'driver': drivers,
                'growth factor': drivers,
                'restraint': restraints,
                'challenge': restraints,
                'opportunit': opportunities
            }

            for tag in soup.find_all(['h2', 'h3', 'h4', 'strong', 'b']):
                header_text = tag.get_text(strip=True).lower()
                target_list = None
                for k, lst in section_map.items():
                    if k in header_text and len(header_text) < 45:
                        target_list = lst
                        break
                
                if target_list is not None and len(target_list) < 3:
                    curr = tag.find_next_sibling()
                    if not curr and tag.parent:
                        curr = tag.parent.find_next_sibling()
                    steps = 0
                    while curr and steps < 3 and len(target_list) < 3:
                        if curr.name in ['h2', 'h3', 'h4'] or (curr.name in ['strong', 'b'] and any(k in curr.get_text().lower() for k in section_map)):
                            break
                        txt = curr.get_text(separator=' ', strip=True)
                        if txt and not txt.endswith('?') and len(txt) > 25:
                            sentences = re.split(r'\.\s+', txt)
                            for s in sentences:
                                s_clean = s.strip().rstrip('.')
                                if 20 < len(s_clean) < 180 and s_clean not in target_list:
                                    target_list.append(s_clean)
                                    if len(target_list) >= 3:
                                        break
                        curr = curr.find_next_sibling()
                        steps += 1

        # Fallback to FAQ synthesis if still missing points
        for p in paragraphs:
            t = p.strip()
            if len(drivers) < 3 and "growth driver" in t.lower() and ("include" in t.lower() or "driven by" in t.lower()):
                clean = re.sub(r'^.*?(?:include|driven by)\s*', '', t, flags=re.IGNORECASE).rstrip('.')
                for it in re.split(r'[,;]\s*(?:and\s+)?|\s+and\s+', clean):
                    c = it.strip().capitalize()
                    if len(c) > 15 and c not in drivers and len(drivers) < 3:
                        drivers.append(c)

            if len(restraints) < 3 and ("restraining" in t.lower() or "challenges" in t.lower()) and ("include" in t.lower() or "restricted due to" in t.lower()):
                clean = re.sub(r'^.*?(?:include|restricted due to)\s*', '', t, flags=re.IGNORECASE).rstrip('.')
                for it in re.split(r'[,;]\s*(?:and\s+)?|\s+and\s+', clean):
                    c = it.strip().capitalize()
                    if len(c) > 15 and c not in restraints and len(restraints) < 3:
                        restraints.append(c)

        data["drivers"] = drivers[:3]
        data["restraints"] = restraints[:3]
        data["opportunities"] = opportunities[:3]

    def _validate(self, data: Dict[str, Any]):
        """Validates extracted statistics for logical consistency."""
        reasons = []

        if not data["market_name"]:
            reasons.append("Missing Market Name")
        if not data["base_year"]:
            reasons.append("Missing Base Year")
        if not data["base_value"] or data["base_value"] <= 0:
            reasons.append("Missing or invalid Base Value")
        if not data["forecast_year"]:
            reasons.append("Missing Forecast Year")
        if not data["forecast_value"] or data["forecast_value"] <= 0:
            reasons.append("Missing or invalid Forecast Value")
        if data["cagr"] is None:
            reasons.append("Missing CAGR")

        if data["base_year"] and data["forecast_year"]:
            if data["forecast_year"] <= data["base_year"]:
                reasons.append(f"Forecast year ({data['forecast_year']}) must be after base year ({data['base_year']})")

        u = data.get("unit", "Billion").lower()
        if "billion" in u or "bn" in u:
            data["display_unit"] = "Bn"
        elif "million" in u or "mn" in u:
            data["display_unit"] = "Mn"
        elif "trillion" in u or "tn" in u:
            data["display_unit"] = "Tn"
        else:
            data["display_unit"] = data["unit"]

        if reasons:
            data["status"] = "NEEDS REVIEW"
            data["review_reasons"] = reasons
        else:
            data["status"] = "SUCCESS"

    def _normalize_unit(self, unit_str: str) -> str:
        u = unit_str.lower().strip()
        if u in ("billion", "bn"):
            return "Billion"
        if u in ("million", "mn"):
            return "Million"
        if u in ("trillion", "tn"):
            return "Trillion"
        return unit_str.capitalize()

    def _normalize_curr(self, curr_str: str) -> str:
        c = curr_str.strip().upper()
        if c in ("USD", "$"):
            return "USD"
        if c in ("EUR", "€"):
            return "EUR"
        if c in ("GBP", "£"):
            return "GBP"
        if c in ("INR", "₹"):
            return "INR"
        return c
