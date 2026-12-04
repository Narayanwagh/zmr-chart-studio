# Bulk Market Research Report Link Extractor & 3-PNG Infographic Generator

An automated Python-based market research visualization system that ingests Excel workbooks (.xlsx or .xlsm) containing report URLs, extracts market metrics, segmentation, and dynamics, and generates **three professional PNG images** per market:

1. **Market Revenue Bar Chart** (`[Market Name].png`)
2. **Market Segmentation Infographic** (`[Market Name]-segment.png`)
3. **Drivers, Restraints & Opportunities (DRO) Infographic** (`[Market Name]-DROs.png`)

All three images are exported at **300 DPI high resolution** and saved inside an isolated directory named after each market.

---

## Output Architecture per Market

```
Market_Charts/
│
├── Global AI-Enabled Railway Market/
│   ├── Global AI-Enabled Railway Market.png          # 1. Market Revenue Chart
│   ├── Global AI-Enabled Railway Market-segment.png  # 2. Segmentation Infographic
│   └── Global AI-Enabled Railway Market-DROs.png     # 3. Drivers, Restraints & Opportunities
│
├── Customer Data Platform Market/
│   ├── Customer Data Platform Market.png
│   ├── Customer Data Platform Market-segment.png
│   └── Customer Data Platform Market-DROs.png
│
└── Processing_Log.csv                                # Master 21-column log
```

---

## Visual Design Specifications

### 1. Market Revenue Chart (`[Market Name].png`)
- **Visual Spec**: Aligns with `assets/chart_reference.png`.
- **Layout**: Crisp white background with thin blue border.
- **Title**: Dark navy typography, centered at top: `[Market Name], [Base Year]–[Forecast Year] ([Currency] [Unit])`.
- **Dividers**: Thin blue dashed lines below the title and above the footer.
- **CAGR Badge**: Solid blue rectangle in upper-left displaying the exact source-reported CAGR.
- **Columns**: Blue vertical bars with subtle drop shadows, proportional heights, and thin grey baseline.
- **Labels**: Numerical revenue callouts above the first and last bars; bold blue years beneath each bar.
- **Footnote**: Estimation footnote completely removed per updated specification.

### 2. Market Segmentation Infographic (`[Market Name]-segment.png`)
- **Visual Spec**: Aligns with `assets/segment_reference.png`.
- **Canvas**: Mint-green background (`#cbf1d1`) with thin dark border (800 × 400 aspect ratio, 300 DPI).
- **Header**: Centered bold serif title (`Global [Market Name] Market [Base Year] - [Forecast Year]`).
- **Key Players**: Horizontal comma-separated list of extracted market participants directly under header.
- **Segmentation Panels**: Soft green translucent rounded panels displaying dynamic report categories:
  - Left Panel: Primary categories (e.g. `By Component :`, `By Application :`).
  - Right Panel: Secondary categories (e.g. `By Technology :`, `By End User :`).
- **Center Section**:
  - `Regional Analysis :` listing identified geographic regions.
  - Valuation donut or reported regional share pie chart.
  - Cyan glowing CAGR badge and endpoint revenue callouts with dotted leader lines.
  - **Clean design**: Railway and robot illustrations completely removed.
- **Footer**: Company logo (bottom-left), source attribution (center), and Follow Us card (bottom-right).

### 3. Drivers, Restraints & Opportunities (`[Market Name]-DROs.png`)
- **Visual Spec**: Matching mint-green corporate infographic styling.
- **Canvas**: Mint-green background with outer border.
- **Header**: `Global [Market Name] Market` with subtitle `Drivers, Restraints & Opportunities`.
- **Three Balanced Horizontal Panels**:
  - `▲ MARKET DRIVERS`: Forest green badge with report-supported growth drivers.
  - `▼ MARKET RESTRAINTS`: Rich red badge with reported restraints and limiting factors.
  - `★ MARKET OPPORTUNITIES`: Deep blue badge with reported market opportunities.
- **Content Rules**: Strictly extracted from report text; no manufactured or placeholder claims.
- **Footer**: Consistent company logo, source attribution, and Follow Us card.

---

## Modules Overview

| Module | Description |
| :--- | :--- |
| `bulk_market_chart_generator.py` | Main orchestrator providing both Tkinter GUI and CLI batch commands. |
| `excel_reader.py` | Ingests `.xlsx`/`.xlsm`, extracting hyperlink objects, formulas, and plain URLs. |
| `report_extractor.py` | Single-pass HTTP/Playwright web reader & PyMuPDF extractor. |
| `market_data_parser.py` | High-precision extractor for endpoints, CAGR, players, segments, regions, and DROs. |
| `annual_value_calculator.py` | Calculates intermediate timeline and verifies implied CAGR. |
| `chart_generator.py` | Renders 300 DPI revenue bar chart PNG. |
| `segment_infographic_generator.py` | Renders 300 DPI segmentation infographic PNG. |
| `dro_infographic_generator.py` | Renders 300 DPI Drivers, Restraints & Opportunities PNG. |
| `file_manager.py` | Manages folders, sanitized filenames, and 21-column `Processing_Log.csv`. |

---

## Execution Guide

### Desktop GUI
Run with Python:
```powershell
python bulk_market_chart_generator.py
```
1. Select or browse your Excel workbook.
2. Configure output folder, company logo, and source text.
3. Click **START 3-PNG GENERATION**.
4. Monitor live progress and click **Open Output Folder** when complete.

### CLI Batch Processing
Run from terminal or automated scripts:
```powershell
python bulk_market_chart_generator.py --input "zion_20_reports.xlsx"
```
Optional flags:
- `--output` / `-o`: Destination directory (default: `Market_Charts`).
- `--source` / `-s`: Source attribution text (default: `Zion Market Research`).
- `--logo` / `-l`: Custom logo image path.
