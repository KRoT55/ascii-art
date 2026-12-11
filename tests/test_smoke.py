import numpy as np
import pytest

from ascii_art import CHARSETS, RenderOptions, build_atlas, render_frame
from ascii_art.code_panel import CodePanel
from ascii_art.data import torus_frame
from ascii_art.render import grid_rows


def test_atlas_sorted_by_ink():
    atlas = build_atlas("dense", 14)
    assert atlas.chars[0] == " "
    assert np.all(np.diff(atlas.density) >= 0)
    assert atlas.lut[0] == 0 and atlas.lut[255] == len(atlas.chars) - 1


@pytest.mark.parametrize("charset", list(CHARSETS))
def test_every_charset_builds(charset):
    atlas = build_atlas(charset, 12)
    assert atlas.tiles.ndim == 3 and len(atlas.chars) == atlas.tiles.shape[0]


@pytest.mark.parametrize("mode", ["color", "mono", "green"])
def test_output_shape(mode):
    frame = np.random.default_rng(0).integers(0, 255, (90, 160, 3), dtype=np.uint8)
    opts = RenderOptions(cols=64, mode=mode)
    atlas = opts.atlas()
    out = render_frame(frame, opts, atlas)
    cw, ch = atlas.cell
    assert out.shape == (grid_rows(90, 160, 64, atlas.cell) * ch, 64 * cw, 3)
    assert out.dtype == np.uint8


def test_black_frame_is_pure_background():
    out = render_frame(np.zeros((100, 100, 3), np.uint8), RenderOptions(cols=40, glow=0))
    assert out.max() == 0


def test_brighter_frame_has_more_ink():
    o = RenderOptions(cols=40, mode="mono", glow=0)
    dim = render_frame(np.full((80, 80, 3), 70, np.uint8), o).mean()
    bright = render_frame(np.full((80, 80, 3), 230, np.uint8), o).mean()
    assert bright > dim > 0


def test_demo_torus_and_code_panel():
    frame = torus_frame(0.5, size=200, n_theta=60, n_phi=180)
    assert frame.shape == (200, 200, 3) and frame.max() > 0
    panel = CodePanel("x = 1\n# comment\nprint('hi')", 400, 200).render(10)
    assert panel.shape == (200, 400, 3)
