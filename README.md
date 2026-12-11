<p align="center"><img src="reports/figures/cover.gif" width="100%" alt="spinning torus rendered as colored ASCII"></p>

# ascii-art

> Any video or image → colored ASCII art, reel-ready. Fully vectorised numpy renderer: **32 fps end-to-end on a 720×720 clip at 120 columns** on one CPU core, with optional 1080×1920 output where the source code types itself under the art.

![python](https://img.shields.io/badge/python-3.10+-0aac23?style=flat-square) ![status](https://img.shields.io/badge/status-v0.1-0aac23?style=flat-square) ![opencv](https://img.shields.io/badge/OpenCV-numpy-0aac23?style=flat-square) ![portfolio](https://img.shields.io/badge/%3EK55-portfolio-39ff88?labelColor=07110a&style=flat-square)

**Part of:** [KRoT55 portfolio](https://github.com/KRoT55)

---

## 🎯 Goal
ASCII-art reels ("Malenia from Elden Ring in raw ASCII with the code running underneath") get thousands of likes, and every comment section is the same: *"Code?"*. This project is that code: a small, fast, readable converter that turns any clip into the style — color, terminal green or mono — and can export the vertical reel layout directly.

## 🧩 Task
- **Input:** a video (`.mp4`, `.mov`, …) or an image.
- **Output:** H.264 MP4 (source audio kept) or PNG; optional 1080×1920 reel with a code panel.
- **Success metric:** real-time or faster at reel quality (≥ 30 fps at 120 columns), clean background, saturated colors stay solid.

## 📦 Data
| Source | Size | License |
|---|---|---|
| Procedural torus (`data.py`, homage to Andy Sloane's *donut.c*) | 6 s · 720×720 · 30 fps | generated here, no restrictions |
| Your own clips | any | yours |

The demo is generated locally, so the repo needs no downloads. **Game characters and game footage belong to their studios**: fine for fan reels, but do not sell renders of them; the code is yours to use.

## 🛠 Implementation
```
video ─► cv2 frames ─► render_frame() ─► [code panel] ─► [9:16 canvas] ─► ffmpeg H.264 ─► mux source audio
```
`render_frame` in five vectorised steps ([render.py](src/ascii_art/render.py)):
1. **Downscale** the frame to one pixel per character cell (`INTER_AREA`), keeping aspect ratio for non-square cells.
2. **Brightness → glyph** through a 256-entry lookup table. Glyphs are sorted by *measured ink coverage* in the actual font, not by a hand-written ramp.
3. **Stitch** pre-rendered glyph tiles: `tiles[idx]` → `(rows, cols, h, w)` → one alpha mask. No per-character drawing.
4. **Paint** per-cell color (saturation boost + brightness floor) over the background.
5. **Bloom**: blurred copy at ¼ resolution, screen-blended, for the neon/CRT glow.

| Module | Role |
|---|---|
| `glyphs.py` | glyph atlas: render each char once, sort by ink, build the LUT |
| `render.py` | one frame → one ASCII image |
| `code_panel.py` | terminal window with syntax-colored code typing itself |
| `video.py` | video/image I/O, reel layout, ffmpeg encode + audio mux |
| `data.py` | procedural torus demo clip |
| `viz.py`, `pipeline.py` | README figures, benchmark, metrics |

## 🤔 Why this way
| Decision | Alternatives | Why |
|---|---|---|
| Glyph atlas + numpy indexing | `PIL.ImageDraw.text` per character | 19,200 draw calls per 160×120 frame vs one fancy-index; the atlas is built once |
| Sort glyphs by measured ink | hand-written `" .:-=+*#%@"` ramp | the real font decides density; works for any custom charset |
| `max(R,G,B)` drives density in color mode | luma only | pure reds/magentas have low luma and dissolved into dots; value keeps them solid |
| Bloom at ¼ resolution | full-res Gaussian | full-res blur was 72% of frame time; ¼-res looks the same, frame 167 → 63 ms |
| `imageio-ffmpeg` | `cv2.VideoWriter` | ships its own ffmpeg (works on Windows), real H.264 + yuv420p that Instagram accepts, audio mux |

Full log: [docs/DECISIONS.md](docs/DECISIONS.md).

## 📊 Results

![](reports/figures/modes.png)
*Three looks from one renderer: `color` keeps the source palette, `green` is the KRoT55 terminal style, `mono` is classic ASCII.*

![](reports/figures/detail.png)
*`--cols` is the detail knob: 40 reads as retro, 160+ starts to look like a picture.*

![](reports/figures/charsets.png)
*Character sets: `dense` (70 glyphs) gives the smoothest tone; `blocks` and `binary` are stylistic.*

![](reports/figures/benchmark.png)
*Render alone: 28 fps at 120 columns, 16 fps at 160, on one core; the full reel (art + code panel + 1080×1920 encode) runs at 11 fps, a 6 s clip in 16 s.*

| `--cols` | ms / frame | fps | output |
|---|---|---|---|
| 40 | 3.0 | 330 | 320×320 |
| 80 | 11.3 | 89 | 640×640 |
| **120** | **35.8** | **28** | 960×960 |
| 160 | 63.1 | 16 | 1280×1280 |
| 240 | 151.8 | 6.6 | 1920×1920 |

End-to-end on the 6 s demo clip: square color video **32 fps**, reel with code panel **11 fps** ([metrics.json](reports/metrics.json)).

## 🚀 Run it
```bash
git clone https://github.com/KRoT55/ascii-art && cd ascii-art
python -m venv .venv && .venv\Scripts\activate    # Windows
pip install -e .

python -m ascii_art my_clip.mp4                          # color ASCII next to the input
python -m ascii_art my_clip.mp4 --reel --code-panel      # 1080x1920 reel, code typing below
python -m ascii_art art.png --mode green --cols 200      # still image, terminal green
python -m ascii_art my_clip.mp4 --charset blocks --glow 0 --seconds 5

python -m ascii_art.pipeline      # demo clip + all README figures + metrics
pytest -q
```
Useful knobs: `--bg` (raise it if the background is noisy), `--contrast`, `--saturation`, `--invert` for light backgrounds, `--charset "your own chars"`.

**Best source clips:** a character on a dark, plain background, strong rim light, little camera shake.

## 🔭 Next steps
- Background removal (rembg / MediaPipe segmentation) so any clip gets a clean black background.
- Edge-aware glyphs (`/ \ | _` along Sobel directions) for sharper silhouettes.
- GPU path (CuPy or a GLSL shader) for 4K and live webcam.
- Export as a looping Wallpaper Engine scene, the most-liked request under the original reel.
