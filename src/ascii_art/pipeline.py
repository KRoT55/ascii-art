"""Entry point: python -m ascii_art.pipeline

Builds the demo clip, renders it in every mode, benchmarks the renderer and
writes all README figures + reports/metrics.json.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import cv2

from . import viz
from .config import FIGURES, REPORTS
from .data import make_demo_clip, torus_frame
from .render import RenderOptions, render_frame
from .video import convert_video


def benchmark(frame, cols_list=(40, 80, 120, 160, 200, 240), repeats: int = 12) -> list[dict]:
    cv2.setNumThreads(1)
    rows = []
    for cols in cols_list:
        opts = RenderOptions(cols=cols)
        atlas = opts.atlas()
        render_frame(frame, opts, atlas)  # warm-up
        t0 = time.perf_counter()
        for _ in range(repeats):
            out = render_frame(frame, opts, atlas)
        ms = (time.perf_counter() - t0) / repeats * 1000
        rows.append({"cols": cols, "ms": round(ms, 1), "fps": round(1000 / ms, 1),
                     "output": f"{out.shape[1]}x{out.shape[0]}"})
        print(f"  cols {cols:>3}: {ms:6.1f} ms/frame  ({1000 / ms:5.1f} fps)  -> {out.shape[1]}x{out.shape[0]}")
    cv2.setNumThreads(0)
    return rows


def main() -> None:
    print("1/5 demo clip")
    clip = make_demo_clip()
    frame = torus_frame(1.3)

    print("2/5 figures")
    viz.mode_grid(frame, FIGURES / "modes.png")
    viz.detail_ladder(frame, FIGURES / "detail.png")
    viz.charset_strip(frame, FIGURES / "charsets.png")

    print("3/5 benchmark")
    bench = benchmark(frame)
    viz.benchmark_chart(bench, FIGURES / "benchmark.png")

    print("4/5 videos")
    square = convert_video(clip, REPORTS / "torus_ascii_color.mp4", RenderOptions(cols=120))
    reel = convert_video(clip, REPORTS / "torus_ascii_reel.mp4", RenderOptions(cols=120),
                         code_panel=True, reel=True)

    print("5/5 cover")
    viz.cover_gif(REPORTS / "torus_ascii_color.mp4", FIGURES / "cover.gif")

    for v in (square, reel):
        v["output"] = str(Path(v["output"]).relative_to(REPORTS.parent)).replace("\\", "/")
    metrics = {"benchmark": bench, "video_square": square, "video_reel": reel}
    (REPORTS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
