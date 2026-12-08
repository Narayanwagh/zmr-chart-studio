"""
png_optimizer.py
Shared helper to ensure every exported PNG is exactly 800x400 px
and compressed below 100 KB while preserving crisp visual quality.
"""

import os
from PIL import Image


def optimize_png(path: str, target_size=(800, 400), max_bytes: int = 98 * 1024) -> str:
    """Resizes if needed to 800x400 and optimizes PNG file size under 100 KB."""
    if not os.path.exists(path):
        return path

    img = Image.open(path)
    if img.size != target_size:
        img = img.resize(target_size, Image.Resampling.LANCZOS)

    # First try lossless RGB/RGBA optimization
    img.save(path, format="PNG", optimize=True)
    if os.path.getsize(path) <= max_bytes:
        return path

    # If still > 98 KB (e.g. dense world map), quantize to 256 -> 128 -> 64 colors
    rgb_img = img.convert("RGB")
    for n_colors in (256, 128, 64):
        q_img = rgb_img.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT)
        q_img.save(path, format="PNG", optimize=True)
        if os.path.getsize(path) <= max_bytes:
            break

    return path
