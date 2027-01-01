"""Pack a matrix of pixel layer IDs into printable terminal characters."""

import numpy as np
from numpy.typing import NDArray

from uniplot.character_sets import (
    BRAILLE_CHARACTER_SET,
    UNICODE_CHARACTER_SET,
    CharacterSet,
)
from uniplot.colors import Color
from uniplot.conversions import convert_matrix_to_rows_of_submatrices


def character_matrix(width: int, height: int, value: str = "") -> NDArray:
    """Allocate space for one glyph and its ANSI color codes per cell."""
    return np.full((height, width), value, dtype="<U25")


def encode_pixels(
    pixels: NDArray,
    character_set: CharacterSet,
    ascii_characters: list[str],
    colors: list[Color] | None,
) -> NDArray:
    """Each cell uses its topmost series for the glyph and foreground color."""
    scale_w, scale_h = character_set.resolution
    cells = convert_matrix_to_rows_of_submatrices(pixels, scale_w, scale_h)
    top = cells.max(axis=2)
    visible = top > 0
    series = top[visible] - 1

    if character_set == CharacterSet.ASCII:
        # Cycle symbols independently of the colors, as in the legend.
        characters = ascii_characters
        glyphs = series % len(characters)
    else:
        characters = (
            BRAILLE_CHARACTER_SET
            if character_set == CharacterSet.BRAILLE
            else UNICODE_CHARACTER_SET
        )
        # Each bit represents one pixel in row-major order. Only the
        # topmost series contributes pixels to a terminal character.
        bits = cells[visible] == top[visible, None]
        weights = 1 << np.arange(scale_w * scale_h)
        glyphs = (bits * weights).sum(axis=1)

    result = character_matrix(width=top.shape[1], height=top.shape[0])
    if colors:
        palette = np.array(
            [[color.colorize(char) for char in characters] for color in colors]
        )
        result[visible] = palette[series % len(colors), glyphs]
    else:
        result[visible] = np.array(characters)[glyphs]
    return result
