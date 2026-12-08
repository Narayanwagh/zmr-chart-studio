"""
chart_generator.py
Module for generating market research revenue bar charts using Matplotlib,
matching the reference design specification.
"""

import os
from typing import Dict, Any, Optional
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from PIL import Image
import numpy as np
from png_optimizer import optimize_png


class ChartGenerator:
    def __init__(self, logo_path: Optional[str] = None, source_attribution: str = "Zion Market Research"):
        self.logo_path = logo_path
        self.source_attribution = source_attribution

        # Professional color palette matching reference image
        self.colors = {
            "border": "#21517d",
            "title": "#083a75",
            "dashed_line": "#7f9ed7",
            "cagr_box": "#1488fc",
            "cagr_text": "#ffffff",
            "bar": "#4c7bd1",
            "bar_shadow": "#cfcfcf",
            "axis_text": "#1e4a7a",
            "data_label": "#083a75",
            "baseline": "#7f9ed7",
            "source_text": "#1e4a7a",
            "footnote": "#718096"
        }

    def generate_chart(self, market_data: Dict[str, Any], output_path: str) -> str:
        """
        Renders a high-resolution 300 DPI PNG chart following the reference design.
        """
        market_name = market_data.get("market_name", "Global Market")
        base_year = market_data.get("base_year", 2025)
        forecast_year = market_data.get("forecast_year", 2034)
        cagr = market_data.get("cagr", 0.0)
        currency = market_data.get("currency", "USD")
        unit = market_data.get("unit", "Billion")
        display_unit = market_data.get("display_unit", "Bn")
        years = market_data.get("years", [base_year, forecast_year])
        values = market_data.get("values", [market_data.get("base_value", 0), market_data.get("forecast_value", 0)])
        footnote = market_data.get("footnote", "")

        # Target 8.0 x 4.0 inches (800 x 400 px) at 100 DPI
        fig = plt.figure(figsize=(8.0, 4.0), dpi=100, facecolor="#ffffff")
        
        # Outer border around entire figure
        fig.patches.extend([
            patches.Rectangle(
                (0.008, 0.012), 0.984, 0.976,
                transform=fig.transFigure,
                fill=False,
                edgecolor=self.colors["border"],
                linewidth=1.2,
                zorder=100
            )
        ])

        # Title at top center with dynamic auto-scaling for long market names
        title_text = f"{market_name}, {base_year}–{forecast_year} ({currency} {unit})"
        if len(title_text) > 85:
            title_fontsize = 8.0
        elif len(title_text) > 65:
            title_fontsize = 9.2
        elif len(title_text) > 48:
            title_fontsize = 10.2
        else:
            title_fontsize = 11.5

        fig.text(
            0.5, 0.91, title_text,
            ha="center", va="center",
            fontsize=title_fontsize, fontweight="bold",
            color=self.colors["title"],
            fontfamily="sans-serif",
            wrap=True
        )

        # Top dashed line below title
        fig.add_artist(
            plt.Line2D(
                [0.03, 0.97], [0.84, 0.84],
                transform=fig.transFigure,
                color=self.colors["dashed_line"],
                linestyle="--",
                linewidth=0.9
            )
        )

        # Main chart axis: [left, bottom, width, height]
        ax = fig.add_axes([0.13, 0.23, 0.81, 0.55])
        ax.set_facecolor("#ffffff")

        # Disable all default spines except bottom baseline
        for spine in ["top", "right", "left"]:
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color(self.colors["baseline"])
        ax.spines["bottom"].set_linestyle("--")
        ax.spines["bottom"].set_linewidth(0.8)

        # CAGR Box in upper-left
        # In axes coordinates: x=0.02, y=0.92
        cagr_str = f"CAGR : {cagr:.2f}%" if isinstance(cagr, (int, float)) else f"CAGR : {cagr}"
        ax.text(
            0.02, 0.93, cagr_str,
            transform=ax.transAxes,
            ha="left", va="center",
            fontsize=10, fontweight="bold",
            color=self.colors["cagr_text"],
            bbox=dict(
                boxstyle="square,pad=0.45",
                facecolor=self.colors["cagr_box"],
                edgecolor="none"
            ),
            zorder=10
        )

        # Y-axis label
        y_label_unit = f"Revenue ({currency} {display_unit})" if display_unit != unit else f"Revenue ({currency} {unit})"
        # If reference image uses Mn/Bn:
        if display_unit in ("Bn", "Mn"):
            y_label_unit = f"Revenue ({currency} Mn/Bn)"
        ax.set_ylabel(
            y_label_unit,
            fontsize=8.5, fontweight="normal",
            color="#4a5568",
            labelpad=10
        )
        ax.yaxis.set_ticks([])  # No y-axis numbers or tick marks

        # Plot bars
        x_indices = np.arange(len(years))
        bar_width = 0.52
        max_val = max(values) if values else 1.0
        y_max = max_val * 1.25
        ax.set_ylim(0, y_max)
        ax.set_xlim(-0.7, len(years) - 0.3)

        # 1. Subtle drop shadows (offset slightly to bottom-right)
        shadow_offset_x = 0.05
        shadow_offset_y = max_val * 0.015
        for i, val in enumerate(values):
            ax.bar(
                x_indices[i] + shadow_offset_x,
                max(0, val - shadow_offset_y),
                width=bar_width,
                color=self.colors["bar_shadow"],
                edgecolor="none",
                alpha=0.6,
                zorder=2
            )

        # 2. Main bars
        bars = ax.bar(
            x_indices, values,
            width=bar_width,
            color=self.colors["bar"],
            edgecolor="none",
            zorder=3
        )

        # X-axis ticks & labels (Years)
        ax.set_xticks(x_indices)
        ax.set_xticklabels(
            [str(y) for y in years],
            fontsize=8.5, fontweight="bold",
            color=self.colors["axis_text"]
        )
        ax.tick_params(axis="x", length=0, pad=6)

        # Data Labels above first and last bar
        # First bar
        first_val = values[0]
        ax.text(
            x_indices[0], first_val + (max_val * 0.035),
            f"{first_val:,.2f} {display_unit}".rstrip('0').rstrip('.') if first_val == int(first_val) else f"{first_val:,.2f} {display_unit}",
            ha="center", va="bottom",
            fontsize=8.5, fontweight="bold",
            color=self.colors["data_label"],
            zorder=4
        )

        # Final bar
        last_val = values[-1]
        ax.text(
            x_indices[-1], last_val + (max_val * 0.035),
            f"{last_val:,.2f} {display_unit}".rstrip('0').rstrip('.') if last_val == int(last_val) else f"{last_val:,.2f} {display_unit}",
            ha="center", va="bottom",
            fontsize=8.5, fontweight="bold",
            color=self.colors["data_label"],
            zorder=4
        )

        # Bottom dashed line above footer section
        fig.add_artist(
            plt.Line2D(
                [0.03, 0.97], [0.18, 0.18],
                transform=fig.transFigure,
                color=self.colors["dashed_line"],
                linestyle="--",
                linewidth=0.9
            )
        )

        # Footer Left: Source attribution
        fig.text(
            0.04, 0.09,
            f"Source: {self.source_attribution}",
            ha="left", va="center",
            fontsize=9.5, fontweight="bold",
            color=self.colors["source_text"],
            fontfamily="sans-serif"
        )

        # Footer Right: Logo or clean branding text
        self._add_footer_logo(fig)

        # Save as 800x400 optimized PNG
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        plt.savefig(
            output_path,
            format="png",
            dpi=100,
            facecolor="#ffffff",
            edgecolor="none"
        )
        plt.close(fig)
        optimize_png(output_path)
        return output_path

    def _add_footer_logo(self, fig):
        """Places company logo in bottom right or fallback text."""
        logo_loaded = False
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                logo_img = Image.open(self.logo_path)
                # Ensure RGBA
                if logo_img.mode != "RGBA":
                    logo_img = logo_img.convert("RGBA")
                
                # Scale logo cleanly
                w, h = logo_img.size
                target_height = 55
                scale_factor = target_height / float(h)
                new_size = (int(w * scale_factor), target_height)
                resized_logo = logo_img.resize(new_size, Image.Resampling.LANCZOS)

                # Create separate small axes for logo in bottom right
                logo_ax = fig.add_axes([0.70, 0.03, 0.25, 0.12])
                logo_ax.imshow(resized_logo)
                logo_ax.axis("off")
                logo_loaded = True
            except Exception:
                logo_loaded = False

        if not logo_loaded:
            # Fallback text logo
            fig.text(
                0.95, 0.09,
                self.source_attribution.upper(),
                ha="right", va="center",
                fontsize=9, fontweight="bold",
                color="#083a75"
            )
