"""Category centers stay at 1, 2, ... in data space across view changes."""

from math import ceil, floor
from unicodedata import combining, east_asian_width

from uniplot.discretizer import Axis


def display_width(text: str) -> int:
    return sum(
        2 if east_asian_width(c) in "WF" else 1 for c in text if not combining(c)
    )


def shorten(text: str, width: int) -> str:
    if width <= 0:
        return ""
    if display_width(text) <= width:
        return text
    used = 0
    for i, char in enumerate(text):
        used += display_width(char)
        if used >= width:
            return text[:i] + "…"
    return text


def _positions(labels: list[str], low: float, high: float, size: int, spacing: int):
    # Skip evenly when the available cells cannot separate adjacent labels.
    step = max(1, ceil(spacing * (high - low) / size))
    first = max(1, ceil(low))
    first += (1 - first) % step
    for index in range(first, min(len(labels), floor(high)) + 1, step):
        yield index, labels[index - 1], step


def horizontal_labels(
    labels: list[str], low: float, high: float, width: int, margin: int
) -> str:
    axis = Axis(low, high, width)
    result = " " * margin
    cursor = 0
    for index, label, step in _positions(labels, low, high, width, 2):
        center = axis.category_position(index)
        column = min(width - 1, floor(center))
        slot = width * step / (high - low)
        # Clip the slot at the viewport edge without displacing its neighbors.
        budget = max(
            1, floor(min(width, center + slot / 2) - max(0, center - slot / 2)) - 1
        )
        text = shorten(label, min(width, budget))
        length = display_width(text)
        start = max(cursor, min(column - length // 2, width - length))
        if text and start + length <= width:
            result += " " * (start - cursor) + text
            cursor = start + length
    return result.rstrip()


def vertical_labels(
    labels: list[str],
    low: float,
    high: float,
    height: int,
    pixels_per_row: int,
    *,
    bars: bool = False,
) -> list[str]:
    axis = Axis(low, high, height if bars else height * pixels_per_row)
    rows = [""] * height
    for index, label, _ in _positions(labels, low, high, height, 1):
        if bars:
            # Horizontal bars use the whole category slot, measured from the top.
            row = min(height - 1, floor(axis.category_position(index, reverse=True)))
        else:
            row = height - 1 - round(axis.center(index)) // pixels_per_row
        rows[row] = label
    return rows
