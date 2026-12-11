# Decision log

## 001 — Glyph atlas instead of drawing text
- **Context:** a 160-column frame is ~19k characters; drawing each with PIL is far too slow for video.
- **Options:** PIL text per char · OpenCV `putText` · pre-rendered tiles + numpy indexing.
- **Decision:** render every glyph once into a tile, then `tiles[idx]` builds the whole frame.
- **Why:** one vectorised gather per frame; 160 cols in 46 ms without glow.
- **Trade-offs:** fixed monospace grid, no kerning (not needed for ASCII).

## 002 — Glyph order from measured ink coverage
- **Context:** hand-written ramps don't match a given font; JetBrains Mono's `@` vs `$` differs from Courier.
- **Decision:** sort glyphs by mean alpha of their tile; map brightness by nearest density (charsets ≥ 16 glyphs) or equal bands (small charsets).
- **Why:** with nearest density, `binary` lost its whole dark half (only 3 levels). Equal bands fixed it.

## 003 — Value instead of luma in color mode
- **Context:** the magenta side of the torus came out as sparse dots: magenta's luma is 0.28 even at full brightness.
- **Decision:** `brightness="auto"` → `max(R,G,B)` in color mode, luma in mono/green.
- **Why:** game characters are often saturated red/purple (capes, magic). Value keeps them solid; luma stays right for monochrome output.

## 004 — Bloom at quarter resolution
- **Context:** profiling at 160 cols: 167 ms/frame with glow, 46 ms without. The Gaussian blur was 72% of the time.
- **Decision:** downscale ×4 → blur → upscale → screen blend.
- **Why:** visually identical (a blur is low-frequency anyway); 167 → 63 ms per frame.

## 005 — imageio-ffmpeg for encoding
- **Context:** `cv2.VideoWriter` with `mp4v` is not accepted everywhere and drops audio.
- **Decision:** pipe raw frames into the ffmpeg binary that `imageio-ffmpeg` bundles; libx264, CRF 18, yuv420p; then copy the source audio with `-map 1:a:0?` (optional, works for silent clips).
- **Trade-offs:** one extra dependency (~30 MB wheel).

## 006 — Procedural demo instead of game footage
- **Context:** the repo must run with no downloads, and game footage is copyrighted.
- **Decision:** a numpy torus renderer (donut.c math) generates the demo clip.
- **Why:** reproducible, license-free, and a nod to the most famous ASCII program.
