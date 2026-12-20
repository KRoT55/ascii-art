"""CLI: python -m ascii_art INPUT [-o OUTPUT] [options]

Examples
  python -m ascii_art clip.mp4                         # color ASCII video next to the input
  python -m ascii_art clip.mp4 --reel --code-panel     # 1080x1920 reel with code typing below
  python -m ascii_art boss.png --mode green --cols 200 # still image, terminal green
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .glyphs import CHARSETS
from .render import MODES, RenderOptions
from .video import IMAGE_EXT, convert_image, convert_video


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="ascii_art", description="Video/image -> colored ASCII art")
    p.add_argument("input", type=Path)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--cols", type=int, default=160, help="characters per row (detail level)")
    p.add_argument("--mode", choices=MODES, default="color")
    p.add_argument("--charset", default="dense", help=f"{', '.join(CHARSETS)} or your own characters")
    p.add_argument("--font-size", type=int, default=14)
    p.add_argument("--contrast", type=float, default=1.25)
    p.add_argument("--gamma", type=float, default=0.9)
    p.add_argument("--bg", type=float, default=0.07, help="darkness threshold for empty background")
    p.add_argument("--saturation", type=float, default=1.5)
    p.add_argument("--glow", type=float, default=0.55, help="bloom strength, 0 = off")
    p.add_argument("--brightness", choices=("auto", "luma", "value"), default="auto",
                   help="what drives glyph density; auto = value in color mode, luma otherwise")
    p.add_argument("--autolevel", type=float, default=0.0, metavar="PCT",
                   help="stretch brightness so this percentile of the subject is white (try 97 for dark footage)")
    p.add_argument("--edges", type=float, default=0.0, help="rim light on silhouette edges, try 0.6")
    p.add_argument("--shimmer", type=float, default=0.0, help="glyph flicker per frame, try 0.06")
    p.add_argument("--reveal", type=float, default=0.0, metavar="SEC", help="scan-line reveal at the start")
    p.add_argument("--min-value", type=float, default=0.45, help="color mode: brightness floor of glyphs")
    p.add_argument("--invert", action="store_true", help="for light backgrounds")
    p.add_argument("--code-panel", action="store_true", help="source code types itself under the art")
    p.add_argument("--reel", action="store_true", help="1080x1920 vertical output")
    p.add_argument("--seconds", type=float, help="convert only the first N seconds")
    p.add_argument("--no-audio", action="store_true")
    a = p.parse_args(argv)
    print("ascii-art · made by KRoT55 · github.com/KRoT55", file=sys.stderr)

    opts = RenderOptions(cols=a.cols, charset=a.charset, font_size=a.font_size, mode=a.mode,
                         contrast=a.contrast, gamma=a.gamma, bg_threshold=a.bg,
                         saturation=a.saturation, glow=a.glow, invert=a.invert,
                         brightness=a.brightness, autolevel=a.autolevel,
                         edges=a.edges, shimmer=a.shimmer, min_value=a.min_value)
    is_image = a.input.suffix.lower() in IMAGE_EXT
    out = a.output or a.input.with_name(f"{a.input.stem}_ascii_{a.mode}{'.png' if is_image else '.mp4'}")
    if is_image:
        print(convert_image(a.input, out, opts))
    else:
        stats = convert_video(a.input, out, opts, code_panel=a.code_panel, reel=a.reel,
                              max_seconds=a.seconds, keep_audio=not a.no_audio,
                              reveal=a.reveal)
        print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
