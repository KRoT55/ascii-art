"""One frame -> one ASCII image. Fully vectorised: ~no Python loops per pixel."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .config import BG_TERMINAL, NEON
from .glyphs import GlyphAtlas, build_atlas

MODES = ("color", "mono", "green")
_LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


@dataclass
class RenderOptions:
    cols: int = 160              # characters per row; rows follow the aspect ratio
    charset: str = "dense"       # key of glyphs.CHARSETS or literal characters
    font_size: int = 14
    mode: str = "color"          # color | mono | green
    contrast: float = 1.25
    gamma: float = 0.9
    bg_threshold: float = 0.07   # cells darker than this stay empty (clean background)
    saturation: float = 1.5      # color mode: boost washed-out colors
    min_value: float = 0.45      # color mode: floor for glyph brightness
    invert: bool = False
    autolevel: float = 0.0       # >0: stretch brightness so this percentile of the subject -> white
    brightness: str = "auto"     # luma | value | auto (value in color mode, luma otherwise)
    glow: float = 0.55           # bloom strength, 0 = off
    edges: float = 0.0           # >0: brighten silhouette edges (Sobel) for a rim-light look
    shimmer: float = 0.0         # >0: per-frame brightness noise -> glyphs flicker, still images come alive

    def atlas(self) -> GlyphAtlas:
        return build_atlas(self.charset, self.font_size)


def grid_rows(h: int, w: int, cols: int, cell: tuple[int, int]) -> int:
    """Rows that keep the picture's aspect ratio for non-square character cells."""
    cw, ch = cell
    return max(1, round(cols * (h / w) * (cw / ch)))


def _cell_colors(small: np.ndarray, lum: np.ndarray, o: RenderOptions) -> tuple[np.ndarray, np.ndarray]:
    """Per-cell RGB color in [0,1] and the background color."""
    if o.mode == "color":
        hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)          # H 0..360, S/V 0..1
        hsv[..., 1] = np.clip(hsv[..., 1] * o.saturation, 0, 1)
        hsv[..., 2] = o.min_value + (1 - o.min_value) * hsv[..., 2]
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB), np.zeros(3, np.float32)
    if o.mode == "green":
        neon = np.array(NEON, np.float32) / 255
        col = neon[None, None, :] * (0.35 + 0.65 * lum[..., None])
        return col, np.array(BG_TERMINAL, np.float32) / 255
    if o.mode == "mono":
        col = np.full(small.shape, 0.92, np.float32)
        return col, np.zeros(3, np.float32)
    raise ValueError(f"mode must be one of {MODES}, got {o.mode!r}")


def render_frame(frame_rgb: np.ndarray, opts: RenderOptions | None = None,
                 atlas: GlyphAtlas | None = None, frame_idx: int = 0) -> np.ndarray:
    """RGB uint8 frame (H, W, 3) -> RGB uint8 ASCII image (rows*cell_h, cols*cell_w, 3)."""
    o = opts or RenderOptions()
    atlas = atlas or o.atlas()
    cw, ch = atlas.cell
    h, w = frame_rgb.shape[:2]
    rows = grid_rows(h, w, o.cols, atlas.cell)

    # 1. one pixel per character cell
    small = cv2.resize(frame_rgb, (o.cols, rows), interpolation=cv2.INTER_AREA)
    small = small.astype(np.float32) / 255.0

    # 2. brightness -> glyph index (via the density lookup table)
    # luma = perceived brightness; value = max(R,G,B). Saturated reds/magentas have low
    # luma, so in color mode they would turn into sparse dots - value keeps them solid.
    use_value = o.brightness == "value" or (o.brightness == "auto" and o.mode == "color")
    lum = small.max(axis=2) if use_value else small @ _LUMA
    if o.invert:
        lum = 1.0 - lum
    # auto-levels: dark footage (brown model on black) uses a fraction of the range.
    # Stretch so the chosen percentile of non-background cells becomes full white.
    if o.autolevel > 0:
        subject = lum[lum > o.bg_threshold * 0.5]
        if subject.size:
            hi = max(float(np.percentile(subject, o.autolevel)), 1e-3)
            lum = np.clip(lum / hi, 0.0, 1.0)
            small = np.clip(small / hi, 0.0, 1.0)
    lum = np.clip((lum - 0.5) * o.contrast + 0.5, 0.0, 1.0) ** o.gamma
    if o.edges > 0:
        gx = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)
        edge = np.clip(np.sqrt(gx * gx + gy * gy), 0, 1)
        lum = np.clip(lum + o.edges * edge * (lum > o.bg_threshold), 0, 1)
    if o.shimmer > 0:  # deterministic per frame, so re-renders are identical
        noise = np.random.default_rng(frame_idx).normal(0, o.shimmer, lum.shape).astype(np.float32)
        lum = np.where(lum > o.bg_threshold, np.clip(lum + noise, o.bg_threshold, 1), lum)
    idx = atlas.lut[(lum * 255).astype(np.uint8)]
    idx[lum < o.bg_threshold] = 0

    # 3. stitch glyph tiles into one alpha mask: (rows, cols, ch, cw) -> (rows*ch, cols*cw)
    alpha = atlas.tiles[idx].transpose(0, 2, 1, 3).reshape(rows * ch, o.cols * cw)

    # 4. paint: background + glyph color * alpha
    col, bg = _cell_colors(small, lum, o)
    col = np.repeat(np.repeat(col, ch, axis=0), cw, axis=1)
    out = bg + (col - bg) * alpha[..., None]

    # 5. bloom: blurred copy, screen-blended, gives the CRT/neon glow
    #    Blur is computed at 1/4 resolution and upscaled: same look, ~5x cheaper
    #    (a full-res Gaussian was 70% of the frame time).
    if o.glow > 0:
        H, W = out.shape[:2]
        small_out = cv2.resize(out, (max(1, W // 4), max(1, H // 4)), interpolation=cv2.INTER_AREA)
        blur = cv2.GaussianBlur(small_out, (0, 0), sigmaX=max(cw, ch) * 0.7 / 4)
        blur = cv2.resize(blur, (W, H), interpolation=cv2.INTER_LINEAR)
        out = 1.0 - (1.0 - out) * (1.0 - blur * o.glow)

    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
