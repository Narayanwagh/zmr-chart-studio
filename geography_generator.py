"""
geography_generator.py
Generates the Regional / Geographical Analysis PNG ([Market Name]-Geography.png)
in the FnF greenish-teal theme, highlighting the largest and/or fastest-growing
region/country found in the report with Facts & Factors branding.
"""

import os
import json
from typing import Dict, Any, Optional
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.collections import PatchCollection
from PIL import Image
from png_optimizer import optimize_png


REGION_COUNTRY_SETS = {
    "North America": {"USA", "CAN", "MEX", "GRL", "GTM", "CUB", "HTI", "DOM", "HND", "NIC", "CRI", "PAN", "SLV", "BLZ", "JAM", "BHS"},
    "Latin America": {"BRA", "ARG", "COL", "PER", "VEN", "CHL", "ECU", "BOL", "PRY", "URY", "GUY", "SUR"},
    "Europe": {"GBR", "FRA", "DEU", "ITA", "ESP", "PRT", "POL", "ROU", "NLD", "BEL", "CZE", "GRC", "SWE", "HUN", "AUT", "BLR", "CHE", "BGR", "SRB", "DNK", "FIN", "SVK", "NOR", "IRL", "HRV", "BIH", "ALB", "LTU", "MKD", "SVN", "LVA", "EST", "MNE", "LUX", "UKR", "ISL"},
    "Asia Pacific": {"CHN", "IND", "JPN", "KOR", "IDN", "AUS", "NZL", "THA", "VNM", "MYS", "PHL", "PAK", "BGD", "MMR", "KHM", "LAO", "NPL", "LKA", "TWN", "MNG", "PNG", "PRK"},
    "Middle East & Africa": {"SAU", "ARE", "IRN", "IRQ", "TUR", "EGY", "ZAF", "NGA", "DZA", "MAR", "KEN", "ETH", "TZA", "AGO", "SDN", "LBY", "TUN", "ISR", "JOR", "OMN", "KWT", "QAT", "YEM", "SYR", "AFG"},
}


class GeographyGenerator:
    def __init__(self, logo_path: Optional[str] = None, source_attribution: str = "Zion Market Research"):
        self.logo_path = logo_path
        self.source_attribution = source_attribution
        self.world_data = self._load_world_map()

    def _load_world_map(self):
        assets_dir = os.path.dirname(self.logo_path) if self.logo_path else os.path.join(os.path.dirname(__file__), "assets")
        world_json = os.path.join(assets_dir, "world_map.json")
        if os.path.exists(world_json):
            try:
                with open(world_json, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return None
        return None

    def _draw_world_map(self, ax, highlight_largest: set, highlight_fastest: set):
        if not self.world_data:
            ax.axis("off")
            return

        patches_def, patches_lg, patches_fa = [], [], []
        for feat in self.world_data.get("features", []):
            cid = feat.get("id", "")
            if cid == "ATA":
                continue
            geom = feat["geometry"]
            polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
            in_lg = cid in highlight_largest
            in_fa = cid in highlight_fastest
            for poly in polys:
                ring = poly[0]
                if len(ring) >= 3:
                    p = patches.Polygon(ring, closed=True)
                    if in_lg:
                        patches_lg.append(p)
                    elif in_fa:
                        patches_fa.append(p)
                    else:
                        patches_def.append(p)

        if patches_def:
            ax.add_collection(PatchCollection(patches_def, facecolor="#bfdbfe", edgecolor="#ffffff", linewidth=0.4, alpha=0.95, zorder=1))
        if patches_fa:
            ax.add_collection(PatchCollection(patches_fa, facecolor="#1488fc", edgecolor="#ffffff", linewidth=0.5, alpha=0.95, zorder=2))
        if patches_lg:
            ax.add_collection(PatchCollection(patches_lg, facecolor="#083a75", edgecolor="#ffffff", linewidth=0.5, alpha=0.95, zorder=3))

        ax.set_xlim(-225, 195)
        ax.set_ylim(-58, 84)
        ax.axis("off")

    def generate_geography(self, market_data: Dict[str, Any], output_path: str) -> str:
        market_name = market_data.get("market_name", "Global Market")
        display_market = market_name if market_name.lower().startswith("global ") else f"Global {market_name}"
        short_market = market_name[7:].strip() if market_name.lower().startswith("global ") else market_name

        base_year = market_data.get("base_year", 2025)
        largest_reg = market_data.get("largest_region", "")
        fastest_reg = market_data.get("fastest_region", "")

        highlight_lg = REGION_COUNTRY_SETS.get(largest_reg, set())
        highlight_fa = REGION_COUNTRY_SETS.get(fastest_reg, set()) if fastest_reg != largest_reg else set()

        fig = plt.figure(figsize=(8.0, 4.0), dpi=100, facecolor="#ffffff")

        # Outer border
        fig.patches.append(
            patches.Rectangle((0.002, 0.004), 0.996, 0.992, transform=fig.transFigure, fill=False, edgecolor="#083a75", linewidth=1.2, zorder=100)
        )

        # Top Title & Subtitle
        title_fs = 12.0 if len(display_market) > 45 else 14.5
        fig.text(0.03, 0.93, display_market, ha="left", va="center", fontsize=title_fs, fontweight="bold", color="#334155", zorder=10)
        fig.text(0.03, 0.86, f"Regional Analysis in {base_year}", ha="left", va="center", fontsize=11.5, fontweight="normal", color="#0f172a", zorder=10)

        # World Map
        map_ax = fig.add_axes([0.04, 0.16, 0.92, 0.68], zorder=5)
        self._draw_world_map(map_ax, highlight_lg, highlight_fa)

        def reg_label(name: str, short: str = None):
            disp = short or name
            tags = []
            if name == largest_reg:
                tags.append("Largest")
            if name == fastest_reg:
                tags.append("Fastest-Growing")
            if tags:
                return f"{disp}\n({' & '.join(tags)})", True
            return disp, False

        callouts = [
            (*reg_label("North America"), (-100, 42), (-165, 16), "center"),
            (*reg_label("Europe"), (15, 50), (15, 77), "center"),
            (*reg_label("Asia Pacific", "APAC"), (105, 34), (152, 18), "left"),
            (*reg_label("Latin America"), (-60, -15), (-135, -25), "right"),
            (*reg_label("Middle East & Africa", "MEA"), (25, 10), (72, -18), "left"),
        ]

        for label, is_hi, xy_pt, xy_txt, ha_align in callouts:
            map_ax.plot([xy_pt[0], xy_txt[0]], [xy_pt[1], xy_txt[1]], linestyle="--", color="#083a75" if is_hi else "#475569", linewidth=1.1, zorder=8)
            map_ax.scatter([xy_pt[0]], [xy_pt[1]], s=28, color="#1488fc" if is_hi else "#93c5fd", edgecolor="#083a75", linewidth=0.9, zorder=9)
            map_ax.text(
                xy_txt[0], xy_txt[1], label,
                ha=ha_align, va="center",
                fontsize=8.5 if is_hi else 8.0,
                fontweight="bold",
                color="#083a75" if is_hi else "#1e293b",
                zorder=10
            )

        # Bottom navy banner
        fig.patches.append(
            patches.Rectangle((0.002, 0.004), 0.996, 0.145, transform=fig.transFigure, facecolor="#083a75", edgecolor="none", zorder=15)
        )

        # Banner message mentioning only available largest / fastest region
        if largest_reg and fastest_reg and largest_reg != fastest_reg:
            banner_txt = f"{largest_reg} Holds the Largest Share, While {fastest_reg}\nis Expected to Grow at the Fastest Pace"
        elif largest_reg:
            banner_txt = f"{largest_reg} is Expected to Hold the Largest\n{short_market} Share"
        elif fastest_reg:
            banner_txt = f"{fastest_reg} is Expected to Be the Fastest-Growing\n{short_market} Region"
        else:
            banner_txt = f"Regional Coverage Across North America, Europe,\nAsia Pacific, Latin America, and MEA"

        fig.text(
            0.03, 0.075, banner_txt,
            ha="left", va="center",
            fontsize=10.5, fontweight="bold",
            color="#ffffff", linespacing=1.3, zorder=20
        )

        # White pill for Zion Market Research logo on bottom right
        fig.patches.append(
            patches.FancyBboxPatch((0.76, 0.025), 0.21, 0.10, boxstyle="round,pad=0.008,rounding_size=0.02", transform=fig.transFigure, facecolor="#ffffff", edgecolor="none", zorder=20)
        )
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                logo_img = Image.open(self.logo_path).convert("RGBA")
                l_ax = fig.add_axes([0.765, 0.03, 0.20, 0.09], zorder=22)
                l_ax.imshow(logo_img)
                l_ax.axis("off")
            except Exception:
                pass

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        plt.savefig(output_path, format="png", dpi=100, facecolor="#ffffff", edgecolor="none")
        plt.close(fig)
        return optimize_png(output_path)
