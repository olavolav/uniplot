import numpy as np
from numpy.typing import NDArray

from uniplot import character_sets, pixel_matrix
from uniplot.colors import COLOR_RESET_CODE
from uniplot.conversions import convert_matrix_to_rows_of_submatrices
from uniplot.discretizer import discretize
from uniplot.options import CharacterSet, Options

Y_GRIDLINE_CHARACTERS = ["▔", "─", "▁"]


def blank_character_matrix(width: int, height: int) -> NDArray:
    """
    Initialize an empty character matrix as a NumPy array.
    """
    return _init_character_matrix(width, height, value=" ")


def render_horizontal_gridline(y: float, options: Options, index: int = 0) -> NDArray:
    """
    Render the pixel matrix that only consists of a line where the `y` value is.

    Because a character is higher than wide, this is rendered with "super-resolution"
    Unicode characters.
    """
    pixels = _init_character_matrix(width=options.width, height=options.height)
    if y < options.y_min or y >= options.y_max:
        return pixels

    if options.character_set == CharacterSet.ASCII:
        y_index = (
            options.height
            - 1
            - discretize(
                x=y, x_min=options.y_min, x_max=options.y_max, steps=options.height
            )
        )
        character = "─"
        if options.y_gridlines_color and len(options.y_gridlines_color) > 0:
            color = options.y_gridlines_color[index % len(options.y_gridlines_color)]
            character = color.colorize(character)
        pixels[y_index, :] = character
    else:
        y_index_superresolution = (
            3 * options.height
            - 1
            - discretize(
                x=y, x_min=options.y_min, x_max=options.y_max, steps=3 * options.height
            )
        )
        y_index = int(y_index_superresolution / 3)
        character = Y_GRIDLINE_CHARACTERS[y_index_superresolution % 3]
        if options.y_gridlines_color and len(options.y_gridlines_color) > 0:
            color = options.y_gridlines_color[index % len(options.y_gridlines_color)]
            character = color.colorize(character)
        pixels[y_index, :] = character

    return pixels


def render_vertical_gridline(x: float, options: Options, index: int = 0) -> NDArray:
    """
    Render the pixel matrix that only consists of a line where the `x` value is.
    """
    pixels = _init_character_matrix(width=options.width, height=options.height)
    if float(x) < float(options.x_min) or float(x) >= float(options.x_max):
        return pixels

    x_index = discretize(
        x=x, x_min=options.x_min, x_max=options.x_max, steps=options.width
    )

    character = "│"
    if options.x_gridlines_color and len(options.x_gridlines_color) > 0:
        color = options.x_gridlines_color[index % len(options.x_gridlines_color)]
        character = color.colorize(character)
    pixels[:, x_index] = character

    return pixels


def _bar_segments(
    centers: NDArray, heights: list[NDArray], options: Options, width: int
):
    """Lay out whole groups on the final pixel grid, after width limits."""
    assert options._bar_width is not None
    count = len(heights)
    pitch = width / (options.x_max - options.x_min)
    target = pitch * options._bar_width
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
        starts = np.floor(
            (centers - options.x_min) * pitch - (count * size + gaps) / 2 + 0.5
        )
        # Stay inside the edge pixels, retaining a nonzero span even for
        # single-pixel bars so the fill renderer reaches the baseline.
        starts -= 0.125
        extent = size - 1 + 0.25
    else:
        # Even touching bars won't fit. Use the original fractional geometry
        # and let the fill renderer handle overlapping and subpixel segments.
        unit = target / units
        starts = (centers - options.x_min) * pitch - target / 2 - 0.5
        stride = 5 * unit
        extent = 4 * unit

    breaks = np.full(len(centers), np.nan)
    for i, values in enumerate(heights):
        left = starts + i * stride
        xs = np.column_stack((left, left + extent, breaks))
        tops = np.where(values == 0, np.nan, values)
        ys = np.column_stack((tops, tops, breaks))
        yield xs.ravel(), ys.ravel()


def render_points(xs: list[NDArray], ys: list[NDArray], options: Options) -> NDArray:
    # Setup: determine submatrix size, encoder, and character list
    scale_w, scale_h, encoder, char_list = _set_up_submatrix_shape_and_encoders(options)
    full_width = scale_w * options.width
    full_height = scale_h * options.height

    # Render input points into a full pixel matrix
    x_min, x_max = options.x_min, options.x_max
    if options._bar_width is not None:
        points = _bar_segments(xs[0], ys, options, full_width)
        # The fill renderer clips at the centers of the outermost pixels.
        # Pad both sides so fractional bars can fill the entire first and
        # last pixels, even in a one-column plot.
        x_min, x_max = -1.0, float(full_width)
        full_width += 2
    else:
        points = zip(xs, ys)
    px_matrix: NDArray[np.int32] = np.zeros((full_height, full_width), dtype=np.int32)
    for series_index, ((x, y), lines) in enumerate(zip(points, options.lines)):
        px_matrix = pixel_matrix.render(
            xs=x,
            ys=y,
            x_min=x_min,
            x_max=x_max,
            y_min=options.y_min,
            y_max=options.y_max,
            width=full_width,
            height=full_height,
            lines=lines,
            fill=options.fill[series_index % len(options.fill)],
            pixels=px_matrix,
            layer=series_index + 1,
        )  # type: ignore

    if options._bar_width is not None:
        px_matrix = px_matrix[:, 1:-1]

    # Initialize output character matrix
    char_matrix = _init_character_matrix(width=options.width, height=options.height)

    # Break down pixel matrix into submatrices per character cell
    submatrices = convert_matrix_to_rows_of_submatrices(
        px_matrix,
        width_submatrix=scale_w,
        height_submatrix=scale_h,
    )

    color_matrix = submatrices.max(axis=2) - 1  # For optional color use

    if options.character_set != CharacterSet.ASCII:
        max_vals = submatrices.max(axis=2, keepdims=True)
        submatrices = ((submatrices == max_vals) & (max_vals > 0)).astype(int)

    # Encode submatrices into integer values representing character shapes
    int_matrix = (submatrices * encoder).sum(axis=2)
    mask_nonzero = int_matrix != 0

    # Character decoding and assignment
    decoder = np.array(char_list)
    decoder[..., 0] = ""  # Blank character for zero entries
    char_matrix[mask_nonzero] = decoder[int_matrix[mask_nonzero]]

    # Apply color if enabled
    if options.color:
        color_enable_strings = [c.enable_str() for c in options.color]

        decoder_colored = np.array(
            [
                np.char.add(np.char.add(c, char_list), COLOR_RESET_CODE)
                for c in color_enable_strings
            ]
        )
        indices = (
            color_matrix[mask_nonzero] % len(color_enable_strings),
            int_matrix[mask_nonzero],
        )
        decoder_colored[..., 0] = ""
        char_matrix[mask_nonzero] = decoder_colored[indices]

    return char_matrix


def print_raw_pixel_matrix(pixels: NDArray, verbose: bool = False) -> None:
    """
    Just print the pixels.

    Used for testing and debugging.
    """
    join_char = "," if verbose else ""
    for row in pixels:
        print("DEBUG: (" + join_char.join(list(row)) + ")")


###########
# private #
###########


def _init_character_matrix(width: int, height: int, value: str = "") -> NDArray:
    return np.full((height, width), fill_value=value, dtype="<U25")


def _set_up_submatrix_shape_and_encoders(
    options: Options,
) -> tuple[int, int, NDArray, list[str]]:
    if options.character_set == CharacterSet.ASCII:
        return (1, 1, np.array([1], ndmin=3), [" "] + options.force_ascii_characters)
    if options.character_set == CharacterSet.BRAILLE:
        return (
            2,
            4,
            np.array([1, 2, 4, 8, 16, 32, 64, 128], ndmin=3),
            character_sets.BRAILLE_CHARACTER_SET,
        )
    return (2, 2, np.array([1, 2, 4, 8], ndmin=3), character_sets.UNICODE_CHARACTER_SET)
