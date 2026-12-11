"""Glyph atlas: every character pre-rendered once as a small bitmap tile.

Rendering a frame is then pure numpy indexing (tiles[idx]) instead of
drawing thousands of characters with PIL per frame.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import FONT

CHARSETS = {
    "classic": " .:-=+*#%@",
    "dense": " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
    "blocks": " ░▒▓█",
    "binary": " 01",
    "katakana": " ･ｰｼｯﾂﾃﾅﾆﾇﾈﾊﾋﾎﾏﾐﾑﾒﾓﾔﾕﾗﾘﾜ",
}


@dataclass(frozen=True, eq=False)
class GlyphAtlas:
    chars: str            # sorted from emptiest to densest
    tiles: np.ndarray     # (n, cell_h, cell_w) float32 coverage in [0, 1]
    density: np.ndarray   # (n,) coverage normalised to [0, 1]
    lut: np.ndarray       # (256,) brightness byte -> glyph index

    @property
    def cell(self) -> tuple[int, int]:
        """(width, height) of one character cell in pixels."""
        return int(self.tiles.shape[2]), int(self.tiles.shape[1])


@lru_cache(maxsize=16)
def build_atlas(charset: str = "dense", font_size: int = 14, font_path: str | None = None) -> GlyphAtlas:
    """Render each glyph, measure how much ink it has, sort by that ink.

    `charset` is a key of CHARSETS or a literal string of characters.
    """
    chars = "".join(dict.fromkeys(CHARSETS.get(charset, charset)))
    if " " not in chars:
        chars = " " + chars  # cell 0 must be empty: it is the background
    font = ImageFont.truetype(str(font_path or FONT), font_size)
    ascent, descent = font.getmetrics()
    cw, ch = max(1, round(font.getlength("M"))), ascent + descent

    tiles = []
    for c in chars:
        img = Image.new("L", (cw, ch), 0)
        ImageDraw.Draw(img).text((0, 0), c, font=font, fill=255)
        tiles.append(np.asarray(img, dtype=np.float32) / 255.0)
    tiles = np.stack(tiles)

    coverage = tiles.mean(axis=(1, 2))
    order = np.argsort(coverage, kind="stable")
    tiles, coverage = tiles[order], coverage[order]
    chars = "".join(chars[i] for i in order)
    span = max(float(coverage.max() - coverage.min()), 1e-6)
    density = ((coverage - coverage.min()) / span).astype(np.float32)

    # brightness byte -> glyph. Rich charsets: nearest ink density (tone-accurate).
    # Small charsets (blocks, binary): equal brightness bands, otherwise most levels
    # collapse onto the space and the picture loses its dark half.
    levels = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    if len(chars) >= 16:
        lut = np.abs(density[None, :] - levels[:, None]).argmin(axis=1).astype(np.intp)
    else:
        lut = np.minimum((levels * len(chars)).astype(np.intp), len(chars) - 1)
    return GlyphAtlas(chars, tiles, density, lut)
