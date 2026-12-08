"""
segment_pie_generator.py
Generates individual Market Share Pie Chart PNGs per segmentation category
([Market Name]-[Segment Category].png) in the FnF greenish-teal theme,
using approved share ratios without displaying exact percentage numbers on slices.
"""

import os
from typing import Dict, Any, Optional, List
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
from png_optimizer import optimize_png


SHARE_RATIOS = {
    1: [100],
    2: [60, 40],
    3: [40, 35, 25],
    4: [35, 28, 22, 15],
    5: [32, 25, 20, 14, 9],
    6: [28, 22, 18, 14, 10, 8]
}

BLUE_PALETTE = [
    "#083a75", "#1488fc", "#4c7bd1", "#3b82f6",
    "#60a5fa", "#93c5fd", "#1e40af", "#bfdbfe"
]


def get_segment_weights(subsegments: List[str], largest_sub: str = "") -> List[float]:
    """
    Returns share weights for n subsegments, giving the largest share
    to the subsegment identified as largest/dominant in the report.
    """
    n = len(subsegments)
    if n == 0:
        return []
    if n in SHARE_RATIOS:
        base_ratios = list(SHARE_RATIOS[n])
    else:
        # Smooth descending decay for n >= 7 with +2 boost for largest
        raw = [float(n - i) for i in range(n)]
        raw[0] += 2.0
        total = sum(raw)
        base_ratios = [round((r / total) * 100.0, 2) for r in raw]

    # Reorder so largest_sub gets the highest ratio
    if largest_sub and largest_sub in subsegments:
        idx = subsegments.index(largest_sub)
        if idx != 0:
            # Assign base_ratios[0] to idx, remaining ratios to others in order
            weights = [0.0] * n
            weights[idx] = base_ratios[0]
            rem = base_ratios[1:]
            r_ptr = 0
            for i in range(n):
                if i != idx:
                    weights[i] = rem[r_ptr]
                    r_ptr += 1
            return weights
    return base_ratios


class SegmentPieGenerator:
    def __init__(self, logo_path: Optional[str] = None, source_attribution: str = "Zion Market Research"):
        self.logo_path = logo_path
        self.source_attribution = source_attribution

    def generate_all_segment_pies(self, market_data: Dict[str, Any], market_folder: str, base_filename: str) -> List[str]:
        """Generates BOTH lowercase Pie Chart and Doughnut Chart PNGs per segment category."""
        from file_manager import to_slug
        segments = market_data.get("segmentations", {})
        largest_map = market_data.get("largest_subsegments", {})
        generated_paths = []
        mkt_slug = to_slug(base_filename)

        for cat, subs in segments.items():
            if not subs:
                continue
            seg_slug = to_slug(cat)
            largest_sub = largest_map.get(cat, subs[0])

            # 1. Pie Chart (e.g. led-driver-market-by-type.png)
            pie_path = os.path.join(market_folder, f"{mkt_slug}-{seg_slug}.png")
            self.generate_single_pie(market_data, cat, subs, largest_sub, pie_path, is_doughnut=False)
            generated_paths.append(pie_path)

            # 2. Doughnut Chart (e.g. led-driver-market-by-type-doughnut.png)
            donut_path = os.path.join(market_folder, f"{mkt_slug}-{seg_slug}-doughnut.png")
            self.generate_single_pie(market_data, cat, subs, largest_sub, donut_path, is_doughnut=True)
            generated_paths.append(donut_path)

        return generated_paths

    def generate_single_pie(
        self,
        market_data: Dict[str, Any],
        category: str,
        subsegments: List[str],
        largest_sub: str,
        output_path: str,
        is_doughnut: bool = False
    ) -> str:
        market_name = market_data.get("market_name", "Global Market")
        display_market = market_name if market_name.lower().startswith("global ") else f"Global {market_name}"

        base_year = market_data.get("base_year", 2025)
        forecast_year = market_data.get("forecast_year", 2034)
        base_val = market_data.get("base_value", 0)
        cagr = market_data.get("cagr", 0.0)
        cagr_period = market_data.get("cagr_period", f"{base_year+1}-{forecast_year}")
        currency = market_data.get("currency", "USD")
        unit = market_data.get("unit", "Billion")
        display_unit = market_data.get("display_unit", "Bn")
        unit_short = "B" if display_unit == "Bn" else ("M" if display_unit == "Mn" else display_unit)

        weights = get_segment_weights(subsegments, largest_sub)
        # Ensure largest slice gets the richest dark navy color
        colors = []
        pal_idx = 1
        for sub in subsegments:
            if sub == largest_sub:
                colors.append(BLUE_PALETTE[0])
            else:
                colors.append(BLUE_PALETTE[pal_idx % len(BLUE_PALETTE)])
                pal_idx += 1

        fig = plt.figure(figsize=(8.0, 4.0), dpi=100, facecolor="#ffffff")

        # Right sidebar in ZMR rich navy
        fig.patches.append(
            patches.Rectangle((0.75, 0.0), 0.25, 1.0, transform=fig.transFigure, facecolor="#083a75", edgecolor="none", zorder=5)
        )
        # Outer border
        fig.patches.append(
            patches.Rectangle((0.002, 0.004), 0.996, 0.992, transform=fig.transFigure, fill=False, edgecolor="#083a75", linewidth=1.2, zorder=100)
        )

        # Left Title & Subtitle (with dynamic font scaling)
        title_fs = 10.5 if len(display_market) > 45 else (12.0 if len(display_market) > 32 else 13.5)
        fig.text(0.025, 0.92, display_market, ha="left", va="center", fontsize=title_fs, fontweight="bold", color="#0f172a", zorder=10)
        fig.text(0.025, 0.84, f"Share, {category}, {base_year} (%)", ha="left", va="center", fontsize=11, fontweight="normal", color="#334155", zorder=10)

        # Pie or Doughnut chart (no % numbers on slices!)
        pie_ax = fig.add_axes([0.015, 0.06, 0.42, 0.72], zorder=10)
        wedge_cfg = dict(width=0.48, edgecolor="#ffffff", linewidth=1.8) if is_doughnut else dict(edgecolor="#ffffff", linewidth=1.5)
        pie_ax.pie(
            weights,
            colors=colors,
            startangle=90,
            counterclock=False,
            wedgeprops=wedge_cfg,
            autopct=None
        )
        pie_ax.axis("equal")

        # Legend next to pie chart
        n_subs = len(subsegments)
        leg_step = min(0.11, 0.56 / max(1, n_subs))
        leg_y = 0.68 if n_subs <= 5 else 0.72
        leg_fs = 8.4 if n_subs <= 5 else 7.3
        for lbl, col in zip(subsegments, colors):
            fig.patches.append(
                patches.Rectangle((0.445, leg_y - 0.014), 0.018, 0.028, transform=fig.transFigure, facecolor=col, edgecolor="none", zorder=10)
            )
            is_largest = (lbl == largest_sub)
            disp_lbl = lbl if len(lbl) <= 22 else lbl[:19] + "..."
            tag = f"{disp_lbl} (Largest)" if is_largest else disp_lbl
            fig.text(
                0.472, leg_y, tag,
                ha="left", va="center",
                fontsize=leg_fs,
                fontweight="bold" if is_largest else "normal",
                color="#0f172a", zorder=10
            )
            leg_y -= leg_step

        # Right Sidebar: White pill for Zion Market Research logo
        fig.patches.append(
            patches.FancyBboxPatch((0.775, 0.83), 0.20, 0.11, boxstyle="round,pad=0.01,rounding_size=0.02", transform=fig.transFigure, facecolor="#ffffff", edgecolor="none", zorder=10)
        )
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                logo_img = Image.open(self.logo_path).convert("RGBA")
                l_ax = fig.add_axes([0.78, 0.835, 0.19, 0.10], zorder=12)
                l_ax.imshow(logo_img)
                l_ax.axis("off")
            except Exception:
                pass

        # Total Market Size in sidebar
        val_str = f"{base_val:,.1f} {unit_short}" if base_val == round(base_val, 1) else f"{base_val:,.2f} {unit_short}"
        fig.text(0.875, 0.65, val_str, ha="center", va="center", fontsize=20, fontweight="bold", color="#ffffff", zorder=10)
        fig.text(0.875, 0.53, f"Total Market Size\n({currency} {unit}), {base_year}", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#dbeafe", linespacing=1.3, zorder=10)

        # CAGR in sidebar
        cagr_str = f"{cagr:.1f}%" if isinstance(cagr, (int, float)) and cagr == round(cagr, 1) else (f"{cagr:.2f}%" if isinstance(cagr, (int, float)) else f"{cagr}%")
        fig.text(0.875, 0.34, cagr_str, ha="center", va="center", fontsize=21, fontweight="bold", color="#ffffff", zorder=10)
        fig.text(0.875, 0.23, f"CAGR\n{cagr_period}", ha="center", va="center", fontsize=9.5, fontweight="bold", color="#dbeafe", linespacing=1.3, zorder=10)

        fig.text(0.875, 0.06, "www.zionmarketresearch.com", ha="center", va="center", fontsize=7.5, color="#bfdbfe", zorder=10)

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        plt.savefig(output_path, format="png", dpi=100, facecolor="#ffffff", edgecolor="none")
        plt.close(fig)
        return optimize_png(output_path)
