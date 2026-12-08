"""
docx_generator.py
Generates a comprehensive Word (.docx) document containing:
1. Table of Content (all chapters & sub-points, no page numbers)
2. List of Figures (all figures including Attractiveness, Growth Opportunity, Segments, All 6 Regions including Africa, Growth Strategy, SWOT, Research Methodology)
3. List of Tables (all split-year tables for Global + all 6 Regions including Africa)
Stops cleanly at the end of List of Tables.
"""

import os
from typing import Dict, Any, List
import docx
from docx.shared import Pt, RGBColor, Inches


REGIONS_COUNTRIES = [
    ("North America", ["U.S.", "Canada", "Mexico"]),
    ("Europe", ["U.K.", "Germany", "France", "Italy", "Spain", "Russia", "Benelux", "Sweden", "Denmark", "Poland", "Austria", "Rest of Europe"]),
    ("Asia Pacific", ["China", "Japan", "India", "Australia", "South Korea", "Thailand", "Indonesia", "Vietnam", "Malaysia", "Philippines", "Taiwan", "Rest of Asia Pacific"]),
    ("Latin America", ["Brazil", "Argentina", "Colombia", "Chile", "Peru", "Rest of Latin America"]),
    ("Middle East", ["GCC Countries", "Israel", "Turkey", "Iran", "Rest of Middle East"]),
    ("Africa", ["South Africa", "Egypt", "Nigeria", "Algeria", "Morocco", "Rest of Africa"]),
]


class DocxTOCGenerator:
    def __init__(self, source_attribution: str = "Zion Market Research"):
        self.source_attribution = source_attribution

    def generate_docx(self, market_data: Dict[str, Any], output_path: str) -> str:
        doc = docx.Document()

        market = market_data.get("market_name", "Global Market")
        if market.lower().startswith("global "):
            short_market = market[7:].strip()
            global_market = market
        else:
            short_market = market
            global_market = f"Global {market}"

        base_year = int(market_data.get("base_year") or 2025)
        forecast_year = int(market_data.get("forecast_year") or 2034)
        hist_start = base_year - 5  # e.g., 2020 - 2034 when base is 2025
        split_mid = base_year + 1   # e.g., 2020 - 2026 and 2027 - 2034

        currency = market_data.get("currency", "USD")
        unit = market_data.get("unit", "Billion")
        unit_label = f"{currency} {unit}"

        segments: Dict[str, List[str]] = market_data.get("segmentations", {})
        if not segments:
            segments = {"By Type": ["Segment 1", "Segment 2"]}

        players: List[str] = market_data.get("key_players", [])
        if not players:
            players = ["Key Player 1", "Key Player 2", "Key Player 3"]

        def add_section_heading(text: str):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(text)
            run.bold = True
            run.font.size = Pt(15)
            run.font.color.rgb = RGBColor(8, 58, 117)  # ZMR Navy

        def add_item(text: str, bold: bool = False, indent: float = 0.0):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            if indent > 0:
                p.paragraph_format.left_indent = Inches(indent)
            run = p.add_run(text)
            run.bold = bold
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(15, 23, 42)

        # ==========================================================
        # 1. TABLE OF CONTENT (No page numbers)
        # ==========================================================
        add_section_heading("Table of Content")

        # Chapter 1
        add_item("Chapter No. 1 : Introduction", bold=True)
        add_item("1.1. Report Description", indent=0.25)
        add_item("1.1.1. Purpose of the Report", indent=0.50)
        add_item("1.1.2. USP & Key Offerings", indent=0.50)
        add_item("1.2. Key Benefits for Stakeholders", indent=0.25)
        add_item("1.3. Target Audience", indent=0.25)
        add_item("1.4. Report Scope", indent=0.25)

        # Chapter 2
        add_item("Chapter No. 2 : Executive Summary", bold=True)
        add_item(f"2.1. {short_market} Snapshot", indent=0.25)
        add_item(f"2.2. {global_market}, Revenue ({unit_label}), {hist_start} - {forecast_year}", indent=0.25)
        add_item("2.3. Competition Analysis", indent=0.25)

        # Chapter 3
        add_item(f"Chapter No. 3 : {short_market} – Industry Analysis", bold=True)
        add_item("3.1. Introduction", indent=0.25)
        add_item("3.2. Market Drivers", indent=0.25)
        add_item("3.2.1. Driving Factor 1 Analysis", indent=0.50)
        add_item("3.2.2. Driving Factor 2 Analysis", indent=0.50)
        add_item("3.2.3. Driving Factor 3 Analysis", indent=0.50)
        add_item("3.3. Market Restraints", indent=0.25)
        add_item("3.3.1. Restraining Factor 1 Analysis", indent=0.50)
        add_item("3.3.2. Restraining Factor 2 Analysis", indent=0.50)
        add_item("3.3.3. Restraining Factor 3 Analysis", indent=0.50)
        add_item("3.4. Growth Opportunities", indent=0.25)
        add_item("3.4.1. Opportunity 1", indent=0.50)
        add_item("3.4.2. Opportunity 2", indent=0.50)
        add_item("3.5. Porter’s Five Forces Analysis", indent=0.25)
        add_item("3.6. Value Chain Analysis", indent=0.25)
        add_item("3.7. PESTEL Analysis", indent=0.25)

        # Chapter 4
        add_item("Chapter No. 4 : Key Investment Pockets Analysis", bold=True)
        add_item("4.1. Top Investment Pockets", indent=0.25)
        add_item(f"4.1.1. {short_market} Attractiveness Analysis, By Region", indent=0.50)
        for idx, seg_cat in enumerate(segments.keys(), start=2):
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"4.1.{idx}. {short_market} Attractiveness Analysis, By {clean_cat}", indent=0.50)

        # Chapter 5
        add_item("Chapter No. 5 : Absolute Revenue Growth Opportunity", bold=True)
        add_item("5.1. Absolute Revenue Growth Opportunity", indent=0.25)
        add_item("5.1.1. Absolute Revenue Growth Opportunity, By Region", indent=0.50)
        for idx, seg_cat in enumerate(segments.keys(), start=2):
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"5.1.{idx}. Absolute Revenue Growth Opportunity, By {clean_cat}", indent=0.50)

        # Chapter 6
        add_item("Chapter No. 6 : Analysis Competitive Landscape", bold=True)
        add_item(f"6.1. Company Market Share Analysis – {base_year}", indent=0.25)
        add_item(f"6.1.1. {global_market}: Company Revenue Market Share, {base_year}", indent=0.50)
        add_item(f"6.2. {global_market} Company Revenue Market Share, {base_year}", indent=0.25)
        add_item("6.3. Strategic Developments", indent=0.25)
        add_item("6.3.1. Acquisitions & Mergers", indent=0.50)
        add_item("6.3.2. New Product Launch", indent=0.50)
        add_item("6.3.3. Regional Expansion", indent=0.50)

        # Chapters 7+ : Dynamic Segment Analysis
        ch_num = 7
        for seg_cat, subs in segments.items():
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"Chapter No. {ch_num} : {short_market} – By {clean_cat} Segment Analysis", bold=True)
            add_item(f"{ch_num}.1. {short_market} Overview, by {clean_cat} Segment", indent=0.25)
            add_item(f"{ch_num}.1.1. {short_market} Revenue Share, By {clean_cat}, {base_year} and {forecast_year}", indent=0.50)
            for idx, sub in enumerate(subs, start=2):
                add_item(f"{ch_num}.{idx}. {sub}", indent=0.25)
            ch_num += 1

        # Regional Analysis Chapter
        add_item(f"Chapter No. {ch_num} : {short_market} – Regional Analysis", bold=True)
        add_item(f"{ch_num}.1. {short_market} Overview, by Region Segment", indent=0.25)
        add_item(f"{ch_num}.1.1. {global_market} Revenue Share, By Region, {base_year} and {forecast_year}", indent=0.50)
        add_item(f"{ch_num}.1.2. Regions", indent=0.50)
        add_item(f"{ch_num}.1.3. {global_market} Revenue, By Region, {hist_start} - {forecast_year} ({unit_label})", indent=0.50)
        sub_idx = 4
        for seg_cat in segments.keys():
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"{ch_num}.1.{sub_idx}. {clean_cat}", indent=0.50)
            sub_idx += 1
            add_item(f"{ch_num}.1.{sub_idx}. {global_market} Revenue, By {clean_cat}, {hist_start} - {forecast_year} ({unit_label})", indent=0.50)
            sub_idx += 1
        ch_num += 1

        # 6 Regional Country Analysis Chapters (Including Middle East & Africa)
        for reg, countries in REGIONS_COUNTRIES:
            add_item(f"Chapter No. {ch_num} : {reg} {short_market} – Country Analysis", bold=True)
            add_item(f"{ch_num}.1. {reg} {short_market} Overview, by Country Segment", indent=0.25)
            add_item(f"{ch_num}.1.1. {reg} {short_market} Revenue Share, By Country, {base_year} and {forecast_year}", indent=0.50)
            add_item(f"{ch_num}.2. {reg}", indent=0.25)
            add_item(f"{ch_num}.2.1. {reg} {short_market} Revenue, By Country, {hist_start} - {forecast_year} ({unit_label})", indent=0.50)
            s_idx = 2
            for seg_cat in segments.keys():
                clean_cat = seg_cat.replace("By ", "")
                add_item(f"{ch_num}.2.{s_idx}. {clean_cat}", indent=0.50)
                s_idx += 1
                add_item(f"{ch_num}.2.{s_idx}. {reg} {short_market} Revenue, By {clean_cat}, {hist_start} - {forecast_year} ({unit_label})", indent=0.50)
                s_idx += 1
            for c_idx, country in enumerate(countries, start=3):
                add_item(f"{ch_num}.{c_idx}. {country}", indent=0.25)
            ch_num += 1

        # Company Profiles Chapter
        add_item(f"Chapter No. {ch_num} : Company Profiles", bold=True)
        for p_idx, comp in enumerate(players, start=1):
            add_item(f"{ch_num}.{p_idx}. {comp}", indent=0.25)
            if p_idx == 1:
                add_item(f"{ch_num}.1.1. Company Overview", indent=0.50)
                add_item(f"{ch_num}.1.2. Product Portfolio", indent=0.50)
                add_item(f"{ch_num}.1.3. Financial Overview", indent=0.50)
                add_item(f"{ch_num}.1.4. Recent Developments", indent=0.50)
                add_item(f"{ch_num}.1.5. Growth Strategy", indent=0.50)
                add_item(f"{ch_num}.1.6. SWOT Analysis", indent=0.50)
        ch_num += 1

        # Research Methodology Chapter
        add_item(f"Chapter No. {ch_num} : Research Methodology", bold=True)
        add_item(f"{ch_num}.1. Research Methodology", indent=0.25)
        add_item(f"{ch_num}.2. Phase I - Secondary Research", indent=0.25)
        add_item(f"{ch_num}.3. Phase II - Data Modelling", indent=0.25)
        add_item(f"{ch_num}.3.1. Company Share Analysis Model", indent=0.50)
        add_item(f"{ch_num}.3.2. Revenue Based Modelling", indent=0.50)
        add_item(f"{ch_num}.4. Phase III - Primary Research", indent=0.25)
        add_item(f"{ch_num}.5. Research Limitations", indent=0.25)
        add_item(f"{ch_num}.5.1. Assumptions", indent=0.50)

        # ==========================================================
        # 2. LIST OF FIGURES (Complete, No page numbers)
        # ==========================================================
        doc.add_page_break()
        add_section_heading("List of Figures")

        fig_no = 1
        add_item(f"FIG NO. {fig_no}.  {global_market} Revenue, Revenue ({unit_label}), {hist_start} - {forecast_year}"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  Competition Analysis"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  Porter’s Five Forces Analysis"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  Value Chain Analysis"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  PESTEL Analysis"); fig_no += 1

        # Attractiveness Analysis
        add_item(f"FIG NO. {fig_no}.  {short_market} Attractiveness Analysis, By Region"); fig_no += 1
        for seg_cat in segments.keys():
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"FIG NO. {fig_no}.  {short_market} Attractiveness Analysis, By {clean_cat}"); fig_no += 1

        # Absolute Revenue Growth Opportunity
        add_item(f"FIG NO. {fig_no}.  Absolute Revenue Growth Opportunity, By Region"); fig_no += 1
        for seg_cat in segments.keys():
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"FIG NO. {fig_no}.  Absolute Revenue Growth Opportunity, By {clean_cat}"); fig_no += 1

        # Company Share
        add_item(f"FIG NO. {fig_no}.  Company Revenue Share Analysis, {base_year}"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  {short_market} – Company Revenue Market Share, {base_year}"); fig_no += 1

        # Segments & Subsegments
        for seg_cat, subs in segments.items():
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"FIG NO. {fig_no}.  {short_market} Revenue Share, By {clean_cat}, {base_year} and {forecast_year}"); fig_no += 1
            for sub in subs:
                add_item(f"FIG NO. {fig_no}.  {global_market} for {sub}, Revenue ({unit_label}), {hist_start} - {forecast_year}"); fig_no += 1

        # Region + All 6 Regional Country Shares (including Africa)
        add_item(f"FIG NO. {fig_no}.  {short_market} Revenue Share, By Region, {base_year} and {forecast_year}"); fig_no += 1
        for reg, _ in REGIONS_COUNTRIES:
            add_item(f"FIG NO. {fig_no}.  {reg} {short_market} Revenue Share, By Country, {base_year} and {forecast_year}"); fig_no += 1

        # Growth Strategy, SWOT, Research Methodology
        add_item(f"FIG NO. {fig_no}.  Growth Strategy"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  SWOT Analysis"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  Research Methodology – Detailed View"); fig_no += 1
        add_item(f"FIG NO. {fig_no}.  Research Methodology"); fig_no += 1

        # ==========================================================
        # 3. LIST OF TABLES (Complete, No page numbers, Nothing after)
        # ==========================================================
        doc.add_page_break()
        add_section_heading("List of Tables")

        tbl_no = 1
        add_item(f"TABLE NO. {tbl_no}.  {global_market}: Snapshot"); tbl_no += 1
        add_item(f"TABLE NO. {tbl_no}.  Drivers for the {short_market}: Impact Analysis"); tbl_no += 1
        add_item(f"TABLE NO. {tbl_no}.  Restraints for the {short_market}: Impact Analysis"); tbl_no += 1

        # Global Split Tables (Region + every segment)
        add_item(f"TABLE NO. {tbl_no}.  {global_market} Revenue, By Region, {hist_start} - {split_mid} ({unit_label})"); tbl_no += 1
        add_item(f"TABLE NO. {tbl_no}.  {global_market} Revenue, By Region, {split_mid + 1} - {forecast_year} ({unit_label})"); tbl_no += 1
        for seg_cat in segments.keys():
            clean_cat = seg_cat.replace("By ", "")
            add_item(f"TABLE NO. {tbl_no}.  {global_market} Revenue, By {clean_cat}, {hist_start} - {split_mid} ({unit_label})"); tbl_no += 1
            add_item(f"TABLE NO. {tbl_no}.  {global_market} Revenue, By {clean_cat}, {split_mid + 1} - {forecast_year} ({unit_label})"); tbl_no += 1

        # All 6 Regional Split Tables (Country + every segment)
        for reg, _ in REGIONS_COUNTRIES:
            add_item(f"TABLE NO. {tbl_no}.  {reg} {short_market} Revenue, By Country, {hist_start} - {split_mid} ({unit_label})"); tbl_no += 1
            add_item(f"TABLE NO. {tbl_no}.  {reg} {short_market} Revenue, By Country, {split_mid + 1} - {forecast_year} ({unit_label})"); tbl_no += 1
            for seg_cat in segments.keys():
                clean_cat = seg_cat.replace("By ", "")
                add_item(f"TABLE NO. {tbl_no}.  {reg} {short_market} Revenue, By {clean_cat}, {hist_start} - {split_mid} ({unit_label})"); tbl_no += 1
                add_item(f"TABLE NO. {tbl_no}.  {reg} {short_market} Revenue, By {clean_cat}, {split_mid + 1} - {forecast_year} ({unit_label})"); tbl_no += 1

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        doc.save(output_path)
        return output_path
