import numpy as np
import pytest

from uniplot.character_sets import CharacterSet
from uniplot.discretizer import Axis
from uniplot.layout import Viewport, bar_value_pixels, grouped_bar_layout
from uniplot.options import Options


@pytest.mark.parametrize(
    ("charset", "width", "height"),
    [
        (CharacterSet.ASCII, 7, 3),
        (CharacterSet.BLOCK, 14, 6),
        (CharacterSet.BRAILLE, 14, 12),
    ],
)
def test_viewport_uses_current_dimensions_and_bounds(charset, width, height):
    options = Options(character_set=charset, width=20, height=3, x_min=-3, x_max=4)
    options.width = 7
    view = Viewport.from_options(options)
    assert view.x == Axis(-3, 4, width)
    assert view.y == Axis(0, 1, height)
    options.shift_view_left()
    assert view.x != Viewport.from_options(options).x


def test_bar_value_pixels_clip_and_preserve_tiny_values():
    tips, baseline = bar_value_pixels(
        [np.array([-9, -0.01, 0, np.nan, 0.01, 9])], Axis(-1, 2, 12)
    )
    assert baseline == 3.5
    np.testing.assert_equal(tips[0], [0, 3, np.nan, np.nan, 4, 11])


@pytest.mark.parametrize(
    ("pitch", "stride", "extent"),
    [
        (5, 2, 0.25),  # A pixel between adjacent bars.
        (3, 1, 0.25),  # Touching bars.
        (1, 5 * 0.8 / 14, 4 * 0.8 / 14),  # Fractional fallback.
    ],
)
def test_three_bar_group_spacing(pitch, stride, extent):
    positions = np.array([0.5, 1.5]) * pitch
    starts, actual_stride, actual_extent = grouped_bar_layout(positions, pitch, 3, 0.8)
    assert actual_stride == pytest.approx(stride)
    assert actual_extent == pytest.approx(extent)
    np.testing.assert_allclose(
        starts + actual_stride + actual_extent / 2, positions - 0.5, atol=1e-15
    )
