"""Paths and shared constants."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
ASSETS = Path(__file__).parent / "assets"
FONT = ASSETS / "JetBrainsMono-Regular.ttf"

# KRoT55 "Terminal" palette (same values as pstyle.palette), RGB
BG_TERMINAL = (0x07, 0x11, 0x0A)
NEON = (0x39, 0xFF, 0x88)
NEON_DIM = (0x1F, 0x7A, 0x45)
NEON_BRIGHT = (0xC8, 0xFF, 0xD9)
AMBER = (0xFF, 0xD1, 0x66)

for _p in (DATA_RAW, FIGURES):
    _p.mkdir(parents=True, exist_ok=True)
