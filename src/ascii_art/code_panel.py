"""Terminal panel where source code types itself under the art (the classic reel look)."""
from __future__ import annotations

import keyword
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import AMBER, BG_TERMINAL, FONT, NEON, NEON_BRIGHT, NEON_DIM

_TOKEN = re.compile(r"(#.*$)|(\"[^\"]*\"|'[^']*')|([A-Za-z_]\w*)|(\s+)|(.)")
_KEYWORDS = set(keyword.kwlist) | {"np", "cv2", "self"}


def _tokens(line: str):
    """Yield (text, rgb) chunks with simple syntax colors."""
    for m in _TOKEN.finditer(line):
        comment, string, word, space, other = m.groups()
        if comment:
            yield comment, NEON_DIM
        elif string:
            yield string, AMBER
        elif word:
            yield word, NEON_BRIGHT if word in _KEYWORDS else NEON
        else:
            yield (space or other), NEON


class CodePanel:
    def __init__(self, source: str | Path, width: int, height: int, font_size: int | None = None,
                 chars_per_frame: float = 9.0, title: str = "krot55@portfolio: ~/ascii-art"):
        text = Path(source).read_text(encoding="utf-8") if isinstance(source, Path) else source
        self.code = text.expandtabs(4)
        self.w, self.h = width, height
        self.font = ImageFont.truetype(str(FONT), font_size or max(10, width // 64))
        asc, desc = self.font.getmetrics()
        self.lh = asc + desc + 2
        self.cw = self.font.getlength("M")
        self.cps = chars_per_frame
        self.title = title
        self.header = self.lh + 10

    def render(self, frame_idx: int) -> np.ndarray:
        img = Image.new("RGB", (self.w, self.h), BG_TERMINAL)
        d = ImageDraw.Draw(img)
        # title bar with three dots
        d.rectangle([0, 0, self.w, self.header], fill=(0x0B, 0x1C, 0x11))
        for k, c in enumerate([(0xFF, 0x5F, 0x56), (0xFF, 0xBD, 0x2E), (0x27, 0xC9, 0x3F)]):
            r = self.lh // 4
            cx, cy = 14 + k * (3 * r + 4), self.header // 2
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
        d.text((14 + 3 * (self.lh // 4 * 3 + 4) + 10, 5), self.title, font=self.font, fill=NEON_DIM)
        d.line([0, self.header, self.w, self.header], fill=NEON_DIM, width=1)

        typed = self.code[: int(frame_idx * self.cps) % (len(self.code) + 1)]
        lines = typed.split("\n")
        fit = max(1, (self.h - self.header - 8) // self.lh)
        first = max(0, len(lines) - fit)
        gutter = self.cw * 4.5
        y = self.header + 6
        for n, line in enumerate(lines[first:], start=first + 1):
            d.text((8, y), f"{n:>3}", font=self.font, fill=NEON_DIM)
            x = 8 + gutter
            for chunk, color in _tokens(line):
                d.text((x, y), chunk, font=self.font, fill=color)
                x += self.cw * len(chunk)
            y += self.lh
        # blinking block cursor after the last typed character
        if (frame_idx // 8) % 2 == 0:
            last = lines[-1]
            cx = 8 + gutter + self.cw * len(last)
            cy = self.header + 6 + (len(lines) - 1 - first) * self.lh
            d.rectangle([cx, cy + 2, cx + self.cw - 1, cy + self.lh - 3], fill=NEON)
        d.rectangle([0, 0, self.w - 1, self.h - 1], outline=NEON_DIM)
        return np.asarray(img)
