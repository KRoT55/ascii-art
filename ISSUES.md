# ascii-art — issues

Open problems for this project only. Status: `open` · `blocked` · `done`.

| # | Status | Problem | Next action |
|---|---|---|---|
| 1 | open | Not yet tried on a real game clip (e.g. an Elden Ring boss on a dark background). | Run `python -m ascii_art clip.mp4 --reel --code-panel` on the PC, tune `--bg` / `--contrast`, add a still to README. |
| 2 | open | Busy backgrounds turn into noise. | Next step: background removal (rembg / MediaPipe) behind a `--cutout` flag. |
| 3 | open | `cover.gif` is 2 MB. | Fine for GitHub; if needed, render the cover at 400 px / 10 fps. |
| 4 | open | Depends on `KRoT55/pstyle` only for the benchmark chart (optional extra). | Publish `_brand` as `KRoT55/pstyle` (same as weather-dashboard #3). |
| 5 | done | Glow made rendering 3.6× slower. | Bloom at ¼ resolution: 167 → 63 ms/frame (DECISIONS 004). |
| 6 | done | Magenta / red areas dissolved into dots in color mode. | Value-based brightness in color mode (DECISIONS 003). |
