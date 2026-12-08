"""
dro_infographic_generator.py
Module for generating the Drivers, Restraints & Opportunities (DRO) Infographic PNG
([Market Name]-DROs.png), using the matching mint-green theme and three horizontal rounded panels.
"""

import os
from typing import Dict, Any, Optional, List
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
from png_optimizer import optimize_png


class DROInfographicGenerator:
    def __init__(self, logo_path: Optional[str] = None, source_attribution: str = "Zion Market Research"):
        self.logo_path = logo_path
        self.source_attribution = source_attribution

        # Same palette matching segment_reference.png
        self.colors = {
            "bg": "#cbf1d1",            # Light mint-green background
            "border": "#1b4332",        # Outer border
            "panel_bg": "#bceece",      # Rounded panel background
            "panel_border": "#9adab3",  # Panel border
            "text_dark": "#0a1f12",     # Dark green/black typography
            "text_muted": "#2d5a3f",    # Subdued text
            "card_white": "#ffffff",
            # Section accent badges
            "driver_accent": "#2d6a4f",      # Forest green
            "restraint_accent": "#ba181b",   # Rich red
            "opp_accent": "#0077b6"          # Deep blue
        }

    def generate_infographic(self, market_data: Dict[str, Any], output_path: str) -> str:
        """
        Renders a high-resolution 300 DPI PNG DRO infographic with 3 horizontal panels.
        """
        market_name = market_data.get("market_name", "Global Market")
        drivers = market_data.get("drivers", [])
        restraints = market_data.get("restraints", [])
        opportunities = market_data.get("opportunities", [])

        # Standard 8.0 x 4.0 inches (800 x 400 px) at 100 DPI
        fig = plt.figure(figsize=(8.0, 4.0), dpi=100, facecolor=self.colors["bg"])

        # 1. Outer Border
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

        # 2. Header: Market Title & Subtitle with dynamic scaling
        clean_mkt = market_name
        if clean_mkt.lower().startswith("global "):
            clean_mkt = clean_mkt[7:].strip()
        title_str = f"Global {clean_mkt}"
        title_str = title_str.replace("Market Market", "Market")
        if len(title_str) > 75:
            title_size = 9.5
        elif len(title_str) > 55:
            title_size = 11.0
        elif len(title_str) > 40:
            title_size = 12.0
        else:
            title_size = 13.0

        fig.text(
            0.5, 0.93, title_str,
            ha="center", va="center",
            fontsize=title_size, fontweight="bold",
            color=self.colors["text_dark"],
            fontfamily="serif",
            wrap=True
        )
        fig.text(
            0.5, 0.86, "Drivers, Restraints & Opportunities",
            ha="center", va="center",
            fontsize=10.0, fontweight="bold",
            color=self.colors["text_muted"],
            fontfamily="sans-serif"
        )

        # 3. Three Main Horizontal Panels:
        # Panel 1: Drivers (left: 0.04 to 0.33)
        # Panel 2: Restraints (center: 0.36 to 0.64)
        # Panel 3: Opportunities (right: 0.67 to 0.96)
        panel_y = 0.16
        panel_height = 0.65
        panel_width = 0.29

        self._render_dro_panel(
            fig,
            bbox=[0.035, panel_y, panel_width, panel_height],
            title="MARKET DRIVERS",
            items=drivers,
            accent_color=self.colors["driver_accent"],
            icon_char="▲"
        )

        self._render_dro_panel(
            fig,
            bbox=[0.355, panel_y, panel_width, panel_height],
            title="MARKET RESTRAINTS",
            items=restraints,
            accent_color=self.colors["restraint_accent"],
            icon_char="▼"
        )

        self._render_dro_panel(
            fig,
            bbox=[0.675, panel_y, panel_width, panel_height],
            title="MARKET OPPORTUNITIES",
            items=opportunities,
            accent_color=self.colors["opp_accent"],
            icon_char="★"
        )

        # 4. Footer & Branding
        self._render_footer(fig)

        # Save as optimized 800x400 PNG (< 100 KB)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        plt.savefig(
            output_path,
            format="png",
            dpi=100,
            facecolor=self.colors["bg"],
            edgecolor="none"
        )
        plt.close(fig)
        return optimize_png(output_path)

    def _render_dro_panel(self, fig, bbox: List[float], title: str, items: List[str], accent_color: str, icon_char: str):
        """Renders one of the three balanced DRO rounded panels."""
        bx, by, bw, bh = bbox

        # Rounded panel card
        fig.patches.extend([
            patches.FancyBboxPatch(
                (bx, by), bw, bh,
                boxstyle="round,pad=0.015,rounding_size=0.03",
                transform=fig.transFigure,
                facecolor=self.colors["panel_bg"],
                edgecolor=self.colors["panel_border"],
                linewidth=0.9,
                alpha=0.9,
                zorder=2
            )
        ])

        # Header Badge
        badge_y = by + bh - 0.05
        fig.patches.extend([
            patches.FancyBboxPatch(
                (bx + 0.02, badge_y - 0.02), bw - 0.04, 0.045,
                boxstyle="round,pad=0.008,rounding_size=0.015",
                transform=fig.transFigure,
                facecolor=accent_color,
                edgecolor="none",
                zorder=4
            )
        ])
        fig.text(
            bx + (bw / 2.0), badge_y,
            f"{icon_char}  {title}",
            ha="center", va="center",
            fontsize=8.5, fontweight="bold",
            color="#ffffff",
            fontfamily="sans-serif",
            zorder=5
        )

        # Render bullet points with dynamic font scaling to fit complete sentences inside box
        import textwrap
        curr_y = badge_y - 0.060
        usable_height = curr_y - (by + 0.015)

        presets = [
            (7.0, 34, 0.026, 0.020),
            (6.4, 38, 0.023, 0.017),
            (5.8, 42, 0.020, 0.014),
            (5.3, 46, 0.018, 0.012),
            (4.8, 52, 0.016, 0.010),
        ]

        chosen_preset = presets[-1]
        chosen_wrapped = []
        for fs, width, lh, gap in presets:
            wrapped_list = []
            total_h = 0.0
            for item in items[:3]:
                clean_item = item.strip()
                if clean_item and not clean_item.endswith((".", "!", "?")):
                    clean_item += "."
                lines = textwrap.wrap(clean_item, width=width)
                wrapped_list.append(lines)
                total_h += len(lines) * lh + gap
            if total_h <= usable_height:
                chosen_preset = (fs, width, lh, gap)
                chosen_wrapped = wrapped_list
                break
        if not chosen_wrapped:
            fs, width, lh, gap = chosen_preset
            for item in items[:3]:
                clean_item = item.strip()
                if clean_item and not clean_item.endswith((".", "!", "?")):
                    clean_item += "."
                chosen_wrapped.append(textwrap.wrap(clean_item, width=width))

        fs, width, lh, gap = chosen_preset
        for lines in chosen_wrapped:
            fig.text(
                bx + 0.018, curr_y,
                "•",
                fontsize=fs + 1.2, fontweight="bold",
                color=accent_color,
                ha="left", va="top",
                zorder=6
            )
            fig.text(
                bx + 0.036, curr_y,
                "\n".join(lines),
                fontsize=fs, fontweight="normal",
                color=self.colors["text_dark"],
                ha="left", va="top",
                fontfamily="sans-serif",
                linespacing=1.15,
                zorder=6
            )
            curr_y -= (len(lines) * lh + gap)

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
        # Social media icons image
        social_path = os.path.join(os.path.dirname(self.logo_path), "social_icons.png") if self.logo_path else os.path.join(os.path.dirname(__file__), "assets", "social_icons.png")
        if os.path.exists(social_path):
            try:
                s_img = Image.open(social_path).convert("RGBA")
                s_ax = fig.add_axes([0.80, 0.022, 0.16, 0.048], zorder=12)
                s_ax.imshow(s_img)
                s_ax.axis("off")
            except Exception:
                pass
        else:
            fig.text(
                0.88, 0.045, "• IG   • FB   • X   • YT",
                ha="center", va="center",
                fontsize=6.5, fontweight="bold",
                color=self.colors["text_muted"],
                zorder=11
            )
