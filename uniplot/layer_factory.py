import numpy as np
from numpy.typing import NDArray

from uniplot import layout, pixel_matrix
from uniplot.character_encoding import character_matrix, encode_pixels
from uniplot.discretizer import Axis, discretize
from uniplot.options import CharacterSet, Options

Y_GRIDLINE_CHARACTERS = ["▔", "─", "▁"]


def blank_character_matrix(width: int, height: int) -> NDArray:
    """
    Initialize an empty character matrix as a NumPy array.
    """
    return character_matrix(width, height, value=" ")


def render_horizontal_gridline(y: float, options: Options, index: int = 0) -> NDArray:
    """
    Render the pixel matrix that only consists of a line where the `y` value is.

    Because a character is higher than wide, this is rendered with "super-resolution"
    Unicode characters.
    """
    pixels = character_matrix(width=options.width, height=options.height)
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
    pixels = character_matrix(width=options.width, height=options.height)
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


def render_points(xs: list[NDArray], ys: list[NDArray], options: Options) -> NDArray:
    """Render data at the final viewport size, then encode terminal cells."""
    viewport = layout.Viewport.from_options(options)
    pixels = _render_pixels(xs, ys, options, viewport)
    return encode_pixels(
        pixels, options.character_set, options.force_ascii_characters, options.color
    )


def _render_pixels(
    xs: list[NDArray], ys: list[NDArray], options: Options, viewport: layout.Viewport
) -> NDArray:
    """Return the visible pixel matrix with one-based series IDs."""
    x_axis, y_axis = viewport.x, viewport.y
    fills = options.fill
    horizontal = options._bar_orientation == "horizontal"
    if options._bar_width is not None:
        if horizontal:
            x_axis, y_axis = y_axis, x_axis
            xs, ys = ys, xs
        tips, baseline = layout.bar_value_pixels(ys, y_axis)
        fills = [baseline]
        points = layout.bar_segments(
            xs[0], tips, x_axis, options._bar_width, reverse=horizontal
        )
        # Segments already use pixel coordinates. Pad both ends of the
        # category axis because fill clips at the outermost pixel centers.
        x_axis = Axis(-1.0, float(x_axis.size), x_axis.size + 2)
        y_axis = Axis(0.0, float(max(1, y_axis.size - 1)), y_axis.size)
    else:
        points = zip(xs, ys)
    px_matrix: NDArray[np.int32] = np.zeros((y_axis.size, x_axis.size), dtype=np.int32)
    for series_index, ((x, y), lines) in enumerate(zip(points, options.lines)):
        px_matrix = pixel_matrix.render(
            xs=x,
            ys=y,
            x_min=x_axis.minimum,
            x_max=x_axis.maximum,
            y_min=y_axis.minimum,
            y_max=y_axis.maximum,
            width=x_axis.size,
            height=y_axis.size,
            lines=lines,
            fill=fills[series_index % len(fills)],
            pixels=px_matrix,
            layer=series_index + 1,
        )  # type: ignore

    if options._bar_width is not None:
        px_matrix = px_matrix[:, 1:-1]
        if horizontal:
            # Rotate pixels before packing them into non-square character cells.
            px_matrix = np.rot90(px_matrix, k=-1)

    return px_matrix


def print_raw_pixel_matrix(pixels: NDArray, verbose: bool = False) -> None:
    """
    Just print the pixels.

    Used for testing and debugging.
    """
    join_char = "," if verbose else ""
    for row in pixels:
        print("DEBUG: (" + join_char.join(list(row)) + ")")
