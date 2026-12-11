"""Video / image conversion: frames in -> ASCII frames out -> H.264 MP4 (audio kept)."""
from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image

from .code_panel import CodePanel
from .render import RenderOptions, render_frame

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
REEL_W, REEL_H = 1080, 1920
RENDER_SOURCE = Path(__file__).with_name("render.py")


def _even(img: np.ndarray) -> np.ndarray:
    """H.264 + yuv420p needs even width and height."""
    h, w = img.shape[:2]
    return np.pad(img, ((0, h % 2), (0, w % 2), (0, 0)))


class Composer:
    """Builds the final frame: ASCII art [+ code panel] [+ 9:16 reel canvas]."""

    def __init__(self, opts: RenderOptions, code_panel: bool = False, reel: bool = False,
                 code_source: Path = RENDER_SOURCE, reveal_frames: int = 0):
        self.opts, self.reel = opts, reel
        self.reveal_frames = reveal_frames
        self.atlas = opts.atlas()
        self.code_panel = code_panel
        self.code_source = code_source
        self.panel: CodePanel | None = None

    def __call__(self, frame_rgb: np.ndarray, i: int) -> np.ndarray:
        art = render_frame(frame_rgb, self.opts, self.atlas, frame_idx=i)
        if self.reveal_frames and i < self.reveal_frames:
            art = _reveal(art, i / self.reveal_frames)
        if self.reel:
            scale = REEL_W / art.shape[1]
            art = cv2.resize(art, (REEL_W, round(art.shape[0] * scale)), interpolation=cv2.INTER_AREA)
        if self.code_panel:
            w = art.shape[1]
            if self.panel is None:
                ph = (REEL_H - art.shape[0]) if self.reel else int(w * 0.42)
                self.panel = CodePanel(self.code_source, w, max(ph, int(w * 0.3)))
            art = np.vstack([art, self.panel.render(i)])
        if self.reel:
            art = art[:REEL_H]
            canvas = np.zeros((REEL_H, REEL_W, 3), np.uint8)
            top = (REEL_H - art.shape[0]) // 2 if not self.code_panel else 0
            canvas[top:top + art.shape[0]] = art
            art = canvas
        return _even(art)


def _reveal(art: np.ndarray, progress: float) -> np.ndarray:
    """Top-to-bottom scan: rows above the beam are shown, a bright beam, black below."""
    h = art.shape[0]
    y = int(h * (1 - (1 - progress) ** 2))       # ease-out
    out = np.zeros_like(art)
    out[:y] = art[:y]
    band = slice(max(0, y - 18), y)
    out[band] = np.minimum(out[band].astype(np.int16) + (20, 120, 60), 255).astype(np.uint8)
    if y < h:
        out[y:y + 2] = (57, 255, 136)
    return out


def convert_image(src: Path, dst: Path, opts: RenderOptions) -> Path:
    bgr = cv2.imread(str(src))
    if bgr is None:
        raise FileNotFoundError(src)
    out = render_frame(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), opts)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out).save(dst)
    return dst


def convert_video(src: Path, dst: Path, opts: RenderOptions, code_panel: bool = False,
                  reel: bool = False, max_seconds: float | None = None, crf: int = 18,
                  keep_audio: bool = True, verbose: bool = True, reveal: float = 0.0) -> dict:
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise FileNotFoundError(src)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    if max_seconds:
        total = min(total or 10**9, int(max_seconds * fps))

    compose = Composer(opts, code_panel=code_panel, reel=reel, reveal_frames=int(reveal * fps))
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.gettempdir()) / f"{dst.stem}.{time.time_ns()}.noaudio.mp4"
    writer, size, n, t0 = None, None, 0, time.perf_counter()
    while True:
        if total and n >= total:
            break
        ok, bgr = cap.read()
        if not ok:
            break
        out = compose(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), n)
        if writer is None:
            size = (out.shape[1], out.shape[0])
            writer = imageio_ffmpeg.write_frames(
                str(tmp), size, fps=fps, codec="libx264", pix_fmt_out="yuv420p", quality=None,
                macro_block_size=1, output_params=["-crf", str(crf), "-preset", "veryfast"])
            writer.send(None)
        writer.send(np.ascontiguousarray(out))
        n += 1
        if verbose and n % 30 == 0:
            el = time.perf_counter() - t0
            print(f"\r  frame {n}/{total or '?'}  {n / el:5.1f} fps", end="", flush=True)
    cap.release()
    if writer is None:
        raise RuntimeError(f"no frames read from {src}")
    writer.close()
    elapsed = time.perf_counter() - t0
    if verbose:
        print()

    if keep_audio:  # copy the source audio track if there is one ("1:a?" = optional)
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        cmd = [ff, "-y", "-loglevel", "error", "-i", str(tmp), "-i", str(src),
               "-map", "0:v:0", "-map", "1:a:0?", "-c:v", "copy", "-c:a", "aac", "-shortest", str(dst)]
        subprocess.run(cmd, check=True)
        tmp.unlink(missing_ok=True)
    else:
        dst.write_bytes(tmp.read_bytes())
        tmp.unlink(missing_ok=True)
    return {"frames": n, "seconds": round(elapsed, 2), "fps": round(n / elapsed, 1),
            "size": f"{size[0]}x{size[1]}", "output": str(dst)}

