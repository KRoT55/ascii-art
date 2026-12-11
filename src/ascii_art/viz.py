"""README figures: mode comparison, detail ladder, benchmark chart, animated cover."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import BG_TERMINAL, FONT, NEON, NEON_DIM
from .render import RenderOptions, render_frame


def _label(img: np.ndarray, text: str, size: int = 26) -> np.ndarray:
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(FONT), size)
    pad = 10
    w = d.textlength(text, font=f)
    d.rectangle([12, 12, 12 + w + 2 * pad, 12 + size + 2 * pad], fill=BG_TERMINAL, outline=NEON_DIM)
    d.text((12 + pad, 12 + pad - 2), text, font=f, fill=NEON)
    return np.asarray(im)


def _tile(img: np.ndarray, size: int) -> np.ndarray:
    return cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)


def mode_grid(frame: np.ndarray, path: Path, size: int = 640) -> Path:
    """Original | color | green | mono, 2x2."""
    panels = [_label(_tile(frame, size), "> source")]
    for m in ("color", "green", "mono"):
        panels.append(_label(_tile(render_frame(frame, RenderOptions(mode=m)), size), f"> --mode {m}"))
    grid = np.vstack([np.hstack(panels[:2]), np.hstack(panels[2:])])
    Image.fromarray(grid).save(path)
    return path


def detail_ladder(frame: np.ndarray, path: Path, cols=(40, 80, 160, 240), size: int = 480) -> Path:
    panels = [_label(_tile(render_frame(frame, RenderOptions(cols=c)), size), f"--cols {c}", 22)
              for c in cols]
    Image.fromarray(np.hstack(panels)).save(path)
    return path


def charset_strip(frame: np.ndarray, path: Path, size: int = 480) -> Path:
    sets = ("classic", "dense", "blocks", "binary")
    panels = [_label(_tile(render_frame(frame, RenderOptions(charset=s, cols=120)), size),
                     f"--charset {s}", 22) for s in sets]
    Image.fromarray(np.hstack(panels)).save(path)
    return path


def benchmark_chart(rows: list[dict], path: Path) -> Path:
    """fps vs --cols, drawn through pstyle when it is installed, else plain matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    cols = [r["cols"] for r in rows]
    fps = [r["fps"] for r in rows]
    try:
        import pstyle
        fig, ax = pstyle.figure("Render speed vs detail", "frames per second, 720x720 source, one CPU core",
                                source="own benchmark", project="ascii-art",
                                kpis=[(f"{max(fps):.0f} fps", f"--cols {cols[fps.index(max(fps))]}"),
                                      (f"{rows[-1]['ms']:.0f} ms", f"per frame @ {cols[-1]}")])
        ax.plot(cols, fps, marker="o", label="render_frame")
        ax.set_yscale("log")
        ax.axhline(30, ls="--", lw=1, alpha=0.5)
        ax.text(cols[-1], 31, "30 fps = real time", ha="right", va="bottom", fontsize=10, alpha=0.8)
        pstyle.glow(ax)
        ax.set_xlabel("--cols  (characters per row)")
        ax.set_ylabel("fps (log)")
        pstyle.save(fig, path)
    except ImportError:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 4.5), facecolor="#07110a")
        ax.set_facecolor("#07110a")
        ax.plot(cols, fps, "o-", color="#39ff88")
        ax.set(xlabel="--cols", ylabel="fps", title="Render speed vs detail")
        fig.savefig(path, dpi=150)
    return path


def cover_gif(mp4: Path, path: Path, width: int = 480, fps: int = 12, seconds: float = 3.5) -> Path:
    """Short looping GIF for the README header, via ffmpeg palettegen for clean colors."""
    import subprocess

    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    vf = (f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];"
          f"[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
    subprocess.run([ff, "-y", "-loglevel", "error", "-t", str(seconds), "-i", str(mp4),
                    "-vf", vf, "-loop", "0", str(path)], check=True)
    return path
