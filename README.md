# ZMR Chart Automation Studio (v1.2.5)

**Owner:** Zion Market Research (ZMR) | **Developed by:** Vipin

An automated market research visualization and report-structuring suite for [zionmarketresearch.com](https://www.zionmarketresearch.com/) that ingests Excel workbooks (`.xlsx` / `.xlsm`) containing report URLs and generates standardized **800 × 400 px (< 100 KB)** PNG infographics plus a complete Word TOC/Figures/Tables document per market.

---

## One-Click Installation (Windows PowerShell)

Run this **single command** in PowerShell on any Windows 10/11 PC to install Python (if missing), download the app, install all required libraries + Playwright Chromium, create `Desktop\ZMR_IMAGE_AUTO.xlsx`, and place the **ZMR Chart Studio** shortcut on your Desktop:

```powershell
irm https://raw.githubusercontent.com/Narayanwagh/zmr-chart-studio/main/install.ps1 | iex
```

*(If a fresh PC blocks script execution, run this version instead:)*
```powershell
Set-ExecutionPolicy Bypass -Scope Process -Force; irm https://raw.githubusercontent.com/Narayanwagh/zmr-chart-studio/main/install.ps1 | iex
```

---

## Features

- **Main Market Size Chart (`[slug]-size.png`)**: ZMR blue-and-white revenue bar chart with CAGR callout, Zion Market Research logo, and `Source: Zion Market Research`.
- **Segment Overview Infographic (`[slug]-segment.png`)**: Key players, dynamic segmentation panels, regional analysis, CAGR badge, and vector social media icons.
- **DROs Infographic (`[slug]-dros.png`)**: Complete report-extracted sentences dynamically fitted inside rounded panels with vector social media icons.
- **Segment Pie & Doughnut Charts (`[slug]-[segment].png` & `[slug]-[segment]-doughnut.png`)**: Both Pie and Doughnut options per segment category in ZMR navy/blue palette, automatically assigning the largest share to the report-identified largest subsegment with automatic capitalization & typo cleanup.
- **Geographical Regional Analysis (`[slug]-by-region.png`)**: World map in ZMR navy/blue palette highlighting the largest and/or fastest-growing region from the report.
- **Word Document (`[slug]-toc-figures-tables.docx`)**: Complete Table of Content, List of Figures, and List of Tables dynamically tailored to the report's segments, forecast years, all 6 regions (including Africa), and key players (no page numbers).
- **Optimized Image Size**: All PNGs are exported at **800 × 400 px** and compressed **below 100 KB**.
- **Output Selection Checkboxes**: Choose exactly which outputs to generate (`Main Image`, `Segment Overview`, `DROs`, `Segment Pie & Doughnut`, `Geographical Map`, `Word TOC & Tables`).
- **Persistent Settings**: Configure and save your default Excel directory and default Output directory via **⚙ Settings**.
- **In-App Auto-Updater**: Click **Check for Updates** inside the app to automatically download and apply new releases without opening PowerShell.

---

## CLI Usage (Optional)

```powershell
python bulk_market_chart_generator.py --input "C:\Users\Lenovo\Desktop\ZMR_IMAGE_AUTO.xlsx"
```
