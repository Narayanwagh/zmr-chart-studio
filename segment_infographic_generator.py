"""
segment_infographic_generator.py
Module for generating the Market Segmentation Infographic PNG ([Market Name]-segment.png),
matching the visual design, mint-green palette, panels, and typography of assets/segment_reference.png.
"""

import os
from typing import Dict, Any, Optional, List
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
import numpy as np
from png_optimizer import optimize_png


class SegmentInfographicGenerator:
    def __init__(self, logo_path: Optional[str] = None, source_attribution: str = "Zion Market Research"):
        self.logo_path = logo_path
        self.source_attribution = source_attribution

        # Exact sampled color palette from assets/segment_reference.png
        self.colors = {
            "bg": "#cbf1d1",            # Light mint-green background
            "border": "#1b4332",        # Dark green/black outer border
            "panel_bg": "#bceece",      # Translucent rounded mint panel
            "panel_border": "#9adab3",  # Soft green border for panels
            "text_dark": "#0a1f12",     # Dark green/black typography
            "text_muted": "#2d5a3f",    # Subdued green for labels
            "cagr_bg": "#48cae4",       # Cyan/teal CAGR circular glow
            "cagr_border": "#0096c7",   # Deep teal border
            "pie_red": "#e63946",       # Red accent
            "pie_green": "#52b788",     # Green accent
            "pie_orange": "#f4a261",    # Orange/gold accent
            "pie_navy": "#264653",      # Navy/slate accent
            "pie_blue": "#457b9d",      # Blue accent
            "card_white": "#ffffff"     # White pill for Follow Us
        }

    def generate_infographic(self, market_data: Dict[str, Any], output_path: str) -> str:
        """
        Renders a high-resolution 300 DPI PNG segmentation infographic following reference design.
        """
        market_name = market_data.get("market_name", "Global Market")
        base_year = market_data.get("base_year", 2025)
        forecast_year = market_data.get("forecast_year", 2034)
        base_val = market_data.get("base_value", 0)
        forecast_val = market_data.get("forecast_value", 0)
        cagr = market_data.get("cagr")
        cagr_period = market_data.get("cagr_period", f"{base_year}-{forecast_year}")
        currency = market_data.get("currency", "USD")
        display_unit = market_data.get("display_unit", "Bn")
        key_players = market_data.get("key_players", [])
        segmentations = market_data.get("segmentations", {})
        regions = market_data.get("regions", ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East & Africa"])
        regional_data = market_data.get("regional_data", {})

        # Standard 8.0 x 4.0 inches (800 x 400 px) at 100 DPI
        fig = plt.figure(figsize=(8.0, 4.0), dpi=100, facecolor=self.colors["bg"])

        # 1. Outer Border around canvas
        fig.patches.extend([
            patches.Rectangle(
                (0.005, 0.01), 0.99, 0.98,
                transform=fig.transFigure,
                fill=False,
                edgecolor=self.colors["border"],
                linewidth=1.2,
                zorder=100
            )
        ])

        # 2. Top Header: Market Name (Bold Serif) with dynamic scaling
        clean_mkt = market_name
        if clean_mkt.lower().startswith("global "):
            clean_mkt = clean_mkt[7:].strip()
        title_str = f"Global {clean_mkt} {base_year} - {forecast_year}"
        title_str = title_str.replace("Market Market", "Market")
        if len(title_str) > 85:
            title_size = 9.0
        elif len(title_str) > 65:
            title_size = 10.5
        elif len(title_str) > 50:
            title_size = 11.5
        else:
            title_size = 12.5

        fig.text(
            0.5, 0.94, title_str,
            ha="center", va="center",
            fontsize=title_size, fontweight="bold",
            color=self.colors["text_dark"],
            fontfamily="serif",
            wrap=True
        )

        # 3. Key Players (Directly underneath header)
        if key_players:
            players_str = ", ".join(key_players[:12])
            if len(key_players) > 12 or not any("other" in p.lower() for p in key_players):
                players_str += ", and others."
        else:
            players_str = "Leading global market participants and key industry stakeholders."

        fig.text(
            0.5, 0.88, players_str,
            ha="center", va="center",
            fontsize=6.8, fontweight="normal",
            color=self.colors["text_dark"],
            fontfamily="sans-serif",
            wrap=True
        )

        # 4. Segmentation Categories Layout (Left vs Right)
        cat_keys = list(segmentations.keys())
        left_cats = cat_keys[:2] if len(cat_keys) >= 2 else cat_keys
        right_cats = cat_keys[2:4] if len(cat_keys) >= 4 else (cat_keys[2:] if len(cat_keys) > 2 else [])

        # Left Panel (x: 0.03 to 0.31, y: 0.16 to 0.83)
        self._render_segment_panel(fig, [0.03, 0.16, 0.28, 0.67], left_cats, segmentations)

        # Right Panel (x: 0.69 to 0.97, y: 0.16 to 0.83)
        self._render_segment_panel(fig, [0.69, 0.16, 0.28, 0.67], right_cats, segmentations)

        # 5. Central Section (Regional Analysis + Valuation Graphic)
        self._render_center_section(
            fig,
            regions=regions,
            regional_data=regional_data,
            base_year=base_year,
            forecast_year=forecast_year,
            base_val=base_val,
            forecast_val=forecast_val,
            cagr=cagr,
            cagr_period=cagr_period,
            currency=currency,
            display_unit=display_unit
        )

        # 6. Footer & Branding
        self._render_footer(fig)

        # Save as 800x400 optimized PNG
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        plt.savefig(
            output_path,
            format="png",
            dpi=100,
            facecolor=self.colors["bg"],
            edgecolor="none"
        )
        plt.close(fig)
        optimize_png(output_path)
        return output_path

    def _render_segment_panel(self, fig, bbox: List[float], categories: List[str], segmentations: Dict[str, List[str]]):
        """Draws rounded translucent green panel and bullet lists."""
        bx, by, bw, bh = bbox
        # Add background rounded box
        fig.patches.extend([
            patches.FancyBboxPatch(
                (bx, by), bw, bh,
                boxstyle="round,pad=0.015,rounding_size=0.03",
                transform=fig.transFigure,
                facecolor=self.colors["panel_bg"],
                edgecolor=self.colors["panel_border"],
                linewidth=0.8,
                alpha=0.85,
                zorder=2
            )
        ])

        # Write categories
        curr_y = by + bh - 0.05
        for cat in categories:
            # Category Header
            fig.text(
                bx + 0.02, curr_y, f"{cat} :",
                fontsize=8.5, fontweight="bold",
                color=self.colors["text_dark"],
                ha="left", va="center",
                fontfamily="sans-serif",
                zorder=4
            )
            curr_y -= 0.04

            # Subsegment bullets
            subitems = segmentations.get(cat, [])
            for item in subitems[:5]:
                # Wrap item if too long
                display_item = item if len(item) <= 32 else item[:29] + "..."
                fig.text(
                    bx + 0.03, curr_y, f"•  {display_item}",
                    fontsize=7.2, fontweight="normal",
                    color=self.colors["text_dark"],
                    ha="left", va="center",
                    fontfamily="sans-serif",
                    zorder=4
                )
                curr_y -= 0.034
            curr_y -= 0.03

    def _render_center_section(
        self, fig, regions: List[str], regional_data: Dict[str, float],
        base_year: int, forecast_year: int, base_val: float, forecast_val: float,
        cagr: Optional[float], cagr_period: str, currency: str, display_unit: str
    ):
        """Draws Regional Analysis header, CAGR badge, and clean central visualization."""
        # A. Regional Analysis Header
        fig.text(
            0.5, 0.81, "Regional Analysis :",
            ha="center", va="center",
            fontsize=9.0, fontweight="bold",
            color=self.colors["text_dark"],
            fontfamily="sans-serif"
        )
        reg_line1 = " | ".join(regions[:3])
        reg_line2 = " | ".join(regions[3:])
        fig.text(
            0.5, 0.76, reg_line1,
            ha="center", va="center",
            fontsize=7.2, fontweight="normal",
            color=self.colors["text_dark"]
        )
        if reg_line2:
            fig.text(
                0.5, 0.72, reg_line2,
                ha="center", va="center",
                fontsize=7.2, fontweight="normal",
                color=self.colors["text_dark"]
            )

        # B. CAGR Badge (Left of center graphic)
        # Rounded glowing pill
        cagr_box_x = 0.36
        cagr_box_y = 0.42
        fig.patches.extend([
            patches.Circle(
                (cagr_box_x + 0.04, cagr_box_y + 0.08), 0.065,
                transform=fig.transFigure,
                facecolor=self.colors["cagr_bg"],
                edgecolor=self.colors["cagr_border"],
                linewidth=1.0,
                alpha=0.7,
                zorder=5
            )
        ])
        fig.text(
            cagr_box_x + 0.04, cagr_box_y + 0.115, f"{cagr_period}",
            ha="center", va="center",
            fontsize=6.5, fontweight="bold",
            color="#03045e", zorder=6
        )
        fig.text(
            cagr_box_x + 0.04, cagr_box_y + 0.08, "CAGR",
            ha="center", va="center",
            fontsize=9.5, fontweight="bold",
            color="#03045e", zorder=6
        )
        cagr_display = f"{cagr:.2f}%" if isinstance(cagr, (int, float)) else (f"{cagr}%" if cagr else "N/A")
        fig.text(
            cagr_box_x + 0.04, cagr_box_y + 0.045, cagr_display,
            ha="center", va="center",
            fontsize=8.5, fontweight="bold",
            color="#03045e", zorder=6
        )

        # C. Center Graphic: Pie Chart or Valuation Endpoint Donut
        center_ax = fig.add_axes([0.46, 0.22, 0.22, 0.44])
        center_ax.set_facecolor(self.colors["bg"])

        # Check if actual reported regional data exists
        if regional_data and len(regional_data) >= 2:
            labels = list(regional_data.keys())
            sizes = list(regional_data.values())
            pie_colors = [self.colors["pie_red"], self.colors["pie_green"], self.colors["pie_orange"], self.colors["pie_navy"], self.colors["pie_blue"]]
            center_ax.pie(
                sizes,
                labels=[f"{l}\n{s}%" for l, s in zip(labels, sizes)],
                colors=pie_colors[:len(sizes)],
                autopct=None,
                startangle=140,
                textprops={'fontsize': 6.5, 'color': self.colors['text_dark'], 'weight': 'bold'}
            )
        else:
            # Clean reported endpoint distribution donut (matching reference visual style)
            # Slices representing base year (e.g. 2025) and forecast year (e.g. 2034)
            sizes = [base_val, max(0.1, forecast_val - base_val), base_val * 0.4]
            pie_colors = [self.colors["pie_orange"], self.colors["pie_red"], self.colors["pie_green"]]
            wedges, texts = center_ax.pie(
                sizes,
                colors=pie_colors,
                startangle=200,
                radius=1.0,
                wedgeprops=dict(width=0.6, edgecolor="#ffffff", linewidth=1.5)
            )
            # Internal year text labels
            center_ax.text(0.1, -0.4, f"{base_year}", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#000000")
            center_ax.text(-0.35, 0.35, f"{forecast_year}", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#000000")

        center_ax.axis('equal')

        # D. Endpoint Value Callout Labels with Dotted Leader Lines
        # Base value callout (bottom)
        base_str = f"${base_val:,.2f} {display_unit}" if currency == "USD" else f"{currency} {base_val:,.2f} {display_unit}"
        fig.text(
            0.52, 0.18, base_str,
            ha="right", va="center",
            fontsize=8.5, fontweight="bold",
            color=self.colors["text_dark"],
            zorder=6
        )
        fig.add_artist(
            plt.Line2D(
                [0.53, 0.61], [0.18, 0.18],
                transform=fig.transFigure,
                color="#000000",
                linestyle=":",
                linewidth=1.2,
                zorder=6
            )
        )

        # Forecast value callout (top)
        fc_str = f"${forecast_val:,.2f} {display_unit}" if currency == "USD" else f"{currency} {forecast_val:,.2f} {display_unit}"
        fig.text(
            0.63, 0.68, fc_str,
            ha="left", va="center",
            fontsize=8.5, fontweight="bold",
            color=self.colors["text_dark"],
            zorder=6
        )
        fig.add_artist(
            plt.Line2D(
                [0.55, 0.62], [0.68, 0.68],
                transform=fig.transFigure,
                color="#000000",
                linestyle=":",
                linewidth=1.2,
                zorder=6
            )
        )

    def _render_footer(self, fig):
        """Places company logo (bottom-left), source (bottom-center), and Follow Us (bottom-right)."""
        # Footer Left: Logo
        if self.logo_path and os.path.exists(self.logo_path):
            try:
                logo_img = Image.open(self.logo_path)
                if logo_img.mode != "RGBA":
                    logo_img = logo_img.convert("RGBA")
                w, h = logo_img.size
                target_height = 40
                new_size = (int(w * (target_height / float(h))), target_height)
                resized_logo = logo_img.resize(new_size, Image.Resampling.LANCZOS)

                logo_ax = fig.add_axes([0.02, 0.025, 0.14, 0.09])
                logo_ax.imshow(resized_logo)
                logo_ax.axis("off")
            except Exception:
                fig.text(0.04, 0.06, self.source_attribution, fontsize=8, fontweight="bold", color=self.colors["text_dark"])
        else:
            fig.text(0.04, 0.06, self.source_attribution, fontsize=8, fontweight="bold", color=self.colors["text_dark"])

        # Footer Center: Source attribution
        fig.text(
            0.50, 0.05, f"Source : {self.source_attribution}",
            ha="center", va="center",
            fontsize=8.5, fontweight="bold",
            color=self.colors["text_dark"],
            fontfamily="sans-serif"
        )

        # Footer Right: Follow Us pill
        fig.patches.extend([
            patches.FancyBboxPatch(
                (0.79, 0.02), 0.18, 0.09,
                boxstyle="round,pad=0.01,rounding_size=0.03",
                transform=fig.transFigure,
                facecolor=self.colors["card_white"],
                edgecolor="#c0c0c0",
                linewidth=0.8,
                zorder=10
            )
        ])
        fig.text(
            0.88, 0.08, "Follow Us :",
            ha="center", va="center",
            fontsize=7.5, fontweight="bold",
            color=self.colors["text_dark"],
            zorder=11
        )
        # Social badges: vector social_icons.png inside Follow Us pill
        social_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "social_icons.png")
        if os.path.exists(social_path):
            try:
                soc_img = Image.open(social_path).convert("RGBA")
                soc_ax = fig.add_axes([0.80, 0.025, 0.16, 0.042], zorder=12)
                soc_ax.imshow(soc_img)
                soc_ax.axis("off")
            except Exception:
                fig.text(
                    0.88, 0.045, "• IG   • FB   • X   • YT",
                    ha="center", va="center",
                    fontsize=6.5, fontweight="bold",
                    color=self.colors["text_muted"],
                    zorder=11
                )
        else:
            fig.text(
                0.88, 0.045, "• IG   • FB   • X   • YT",
                ha="center", va="center",
                fontsize=6.5, fontweight="bold",
                color=self.colors["text_muted"],
                zorder=11
            )
