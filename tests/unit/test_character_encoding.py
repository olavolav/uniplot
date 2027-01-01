import numpy as np
import pytest

from uniplot.character_encoding import encode_pixels
from uniplot.character_sets import (
    BRAILLE_CHARACTER_SET,
    UNICODE_CHARACTER_SET,
    CharacterSet,
)
from uniplot.colors import Color


@pytest.mark.parametrize(
    ("charset", "characters"),
    [
        (CharacterSet.BLOCK, UNICODE_CHARACTER_SET),
        (CharacterSet.BRAILLE, BRAILLE_CHARACTER_SET),
    ],
)
def test_all_glyph_masks(charset, characters):
    width, height = charset.resolution
    masks = np.arange(len(characters))[:, None]
    pixels = ((masks >> np.arange(width * height)) & 1).reshape(-1, width)
    encoded = encode_pixels(pixels, charset, [], None)
    assert encoded[:, 0].tolist() == characters


def test_highest_layer_owns_glyph_and_color():
    red = Color.from_terminal("red")
    blue = Color.from_terminal("blue")
    pixels = np.array([[1, 2, 0, 0], [1, 1, 0, 0]])
    encoded = encode_pixels(pixels, CharacterSet.BLOCK, [], [red, blue])
    assert encoded.tolist() == [[blue.colorize("▝"), ""]]
