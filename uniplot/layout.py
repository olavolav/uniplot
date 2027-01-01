"""Viewport-dependent geometry, in pixels, before rasterization."""

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from uniplot.discretizer import Axis
from uniplot.options import Options


@dataclass(frozen=True)
class Viewport:
    """Plot bounds and pixel dimensions after applying terminal width limits."""

    x: Axis
    y: Axis

    @classmethod
    def from_options(cls, options: Options) -> "Viewport":
        columns, rows = options.character_set.resolution
        return cls(
            Axis(options.x_min, options.x_max, options.width * columns),
            Axis(options.y_min, options.y_max, options.height * rows),
        )


def bar_value_pixels(values: list[NDArray], axis: Axis) -> tuple[list[NDArray], float]:
    """Map bar endpoints to pixel cells and zero to a cell boundary."""
    low, high, size = axis.minimum, axis.maximum, axis.size
    zero = min(high, max(low, 0.0))
    origin = axis.edge(zero)
    # Snap the baseline too. On an exact half-pixel tie, let both signs
    # share the middle cell to keep symmetric ranges symmetric.
    if origin % 1 != 0.5:
        origin = round(origin)
    tips = []
    for row in values:
        visible = np.clip(row, low, high)
        edge = np.rint(axis.edge(visible))
        # The line renderer includes both endpoints. Draw the tip in the last
        # occupied cell, keeping at least one pixel for visible nonzero bars.
        positive = np.maximum(min(size - 1, np.floor(origin)), edge - 1)
        negative = np.minimum(max(0, np.ceil(origin) - 1), edge)
        tips.append(
            np.where(
                visible > zero, positive, np.where(visible < zero, negative, np.nan)
            )
        )
    return tips, origin - 0.5


def grouped_bar_layout(
    positions: NDArray, pitch: float, count: int, bar_width: float
) -> tuple[NDArray, float, float]:
    """Return each group's start, the stride between bars and the segment extent.

    Positions and pitch are in pixels. Preserve equal gaps when possible,
    then drop the gaps, then fall back to fractional coordinates.
    """
    target = pitch * bar_width
    # Fit gaps inside the requested group width, not the entire category.
    # A bar is ideally four times as wide as a gap.
    units = 4 * count + count - 1
    # N pixel centers span N - 1 pixels. Never borrow a neighboring slot.
    available = min(int(pitch), int(target) + 1)
    if available >= count:
        gap = max(1, round(target / units)) if available >= 2 * count - 1 else 0
        gaps = gap * (count - 1)
        size = max(1, min(round((target - gaps) / count), int((pitch - gaps) / count)))
        stride: float = size + gap
        starts = np.floor(positions - (count * size + gaps) / 2 + 0.5)
        # Stay inside the edge pixels, retaining a nonzero span even for
        # single-pixel bars so the fill renderer reaches the baseline.
        starts -= 0.125
        extent = size - 1 + 0.25
    else:
        # Even touching bars won't fit. Use the original fractional geometry
        # and let the fill renderer handle overlapping and subpixel segments.
        unit = target / units
        starts = positions - target / 2 - 0.5
        stride = 5 * unit
        extent = 4 * unit

    return starts, stride, extent


def bar_segments(
    centers: NDArray,
    tips: list[NDArray],
    axis: Axis,
    bar_width: float,
    *,
    reverse: bool = False,
) -> Iterator[tuple[NDArray, NDArray]]:
    """Yield one path per series with NaN breaks between bars."""
    positions = axis.category_position(centers, reverse=reverse)
    starts, stride, extent = grouped_bar_layout(
        positions, axis.pitch, len(tips), bar_width
    )
    breaks = np.full(len(centers), np.nan)
    for i, values in enumerate(tips):
        left = starts + i * stride
        xs = np.column_stack((left, left + extent, breaks))
        ys = np.column_stack((values, values, breaks))
        yield xs.ravel(), ys.ravel()
