"""Demo footage: a procedurally rendered spinning torus (homage to Andy Sloane's donut.c).

Generated locally, so the demo needs no downloads and has no copyright strings attached.
Bring your own clips for real use: `python -m ascii_art my_clip.mp4`.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

from .config import DATA_RAW


def torus_frame(t: float, size: int = 720, n_theta: int = 260, n_phi: int = 760) -> np.ndarray:
    """One RGB frame of a lit, rainbow-shaded torus rotated by time t (seconds)."""
    A, B = 1.0 + t * 0.9, 0.4 + t * 0.55
    th = np.linspace(0, 2 * np.pi, n_theta, endpoint=False, dtype=np.float32)[:, None]
    ph = np.linspace(0, 2 * np.pi, n_phi, endpoint=False, dtype=np.float32)[None, :]
    R1, R2, K2 = 1.0, 2.0, 5.0
    K1 = size * K2 * 3 / (8 * (R1 + R2))
    sA, cA, sB, cB = np.sin(A), np.cos(A), np.sin(B), np.cos(B)
    sth, cth, sph, cph = np.sin(th), np.cos(th), np.sin(ph), np.cos(ph)

    cx, cy = R2 + R1 * cth, R1 * sth
    x = cx * (cB * cph + sA * sB * sph) - cy * cA * sB
    y = cx * (sB * cph - sA * cB * sph) + cy * cA * cB
    z = K2 + cA * cx * sph + cy * sA
    ooz = 1.0 / z
    xp = (size / 2 + K1 * ooz * x).astype(np.int32)
    yp = (size / 2 - K1 * ooz * y).astype(np.int32)
    L = cph * cth * sB - cA * cth * sph - sA * sth + cB * (cA * sth - cth * sA * sph)
    light = 0.08 + 0.92 * np.clip(L / np.sqrt(2), 0, 1)

    hue = ((th / (2 * np.pi) + ph / (2 * np.pi) * 0.25 + t * 0.08) % 1.0) * 360
    hsv = np.stack(np.broadcast_arrays(hue, np.full_like(light, 0.85), light), axis=-1)
    rgb = cv2.cvtColor(hsv.reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_HSV2RGB).reshape(-1, 3)

    xp, yp, depth = xp.ravel(), yp.ravel(), ooz.ravel()
    keep = (xp >= 0) & (xp < size) & (yp >= 0) & (yp < size)
    order = np.argsort(depth[keep])               # far first, near last -> near wins
    img = np.zeros((size, size, 3), np.float32)
    img[yp[keep][order], xp[keep][order]] = rgb[keep][order]
    img = cv2.dilate(img, np.ones((3, 3), np.uint8))  # close splat holes
    return (img * 255).astype(np.uint8)


def make_demo_clip(path: Path = DATA_RAW / "torus.mp4", seconds: float = 6.0, fps: int = 30,
                   size: int = 720) -> Path:
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    w = imageio_ffmpeg.write_frames(str(path), (size, size), fps=fps, codec="libx264",
                                    pix_fmt_out="yuv420p", quality=None, macro_block_size=1,
                                    output_params=["-crf", "16", "-preset", "veryfast"])
    w.send(None)
    for i in range(int(seconds * fps)):
        w.send(np.ascontiguousarray(torus_frame(i / fps, size)))
    w.close()
    return path
