from functools import partial
from textwrap import indent

from numpy.typing import NDArray

import uniplot.plot_elements as elements
from uniplot import layer_assembly
from uniplot.axis_labels import categorical
from uniplot.axis_labels.datetime_labels import datetime_labels
from uniplot.axis_labels.extended_talbot_labels import extended_talbot_labels
from uniplot.character_sets import CharacterSet
from uniplot.multi_series import MultiSeries
from uniplot.options import Options


def _text_width_cap(options: Options, left_margin: str) -> int | None:
    if options.line_length_hard_cap is None:
        return None
    return options.line_length_hard_cap - len(left_margin)


def generate_header(y_axis_labels: list[str], options: Options) -> list[str]:
    """
    Generates the header of the plot, so everything above the first line of
    plottable area.
    """
    if not options.title:
        return []

    # Keep the title above the plot if the y axis labels are on the left
    label_width = max(map(categorical.display_width, y_axis_labels))
    labels_on_left = options.y_labels_placement == "left" and label_width > 0
    left_margin = " " * (label_width + 1) if labels_on_left else ""

    title = elements.plot_title(
        options.title,
        width=options.width,
        line_length_hard_cap=_text_width_cap(options, left_margin),
        border_width=0 if options.border is None else 2,
    )
    return [indent(title, left_margin)]


def generate_body(
    x_axis_labels: str,
    y_axis_labels: list[str],
    pixel_character_matrix: NDArray,
    options: Options,
) -> list[str]:
    """
    Generates the body of the plot.
    """
    # Y axis labels on the left are right-aligned, and shift all other lines
    label_width = max(map(categorical.display_width, y_axis_labels))
    labels_on_left = options.y_labels_placement == "left" and label_width > 0
    left_margin = " " * (label_width + 1) if labels_on_left else ""

    lines: list[str] = []
    corners = {"box": "┌┐└┘", "rounded": "╭╮╰╯"}.get(options.border or "")
    side = "│" if corners else ""
    edge = "─" * options.width
    if corners:
        lines.append(f"{left_margin}{corners[0]}{edge}{corners[1]}")
    for y_label, row in zip(y_axis_labels, pixel_character_matrix):
        if labels_on_left:
            padding = " " * (label_width - categorical.display_width(y_label))
            prefix, suffix = f"{padding}{y_label} ", ""
        else:
            prefix, suffix = "", f" {y_label}" if y_label else ""
        lines.append(f"{prefix}{side}{''.join(row)}{side}{suffix}")
    if corners:
        lines.append(f"{left_margin}{corners[2]}{edge}{corners[3]}")

    if len(x_axis_labels) > 0:
        lines.append(left_margin + x_axis_labels)

    # Add legend labels, if labels were specified
    if options.legend_labels is not None:
        legend = elements.legend(
            options.legend_labels,
            width=options.width,
            line_length_hard_cap=_text_width_cap(options, left_margin),
            color=options.color,
            force_ascii_characters=options.force_ascii_characters,
            character_set=options.character_set,
            legend_placement=options.legend_placement,
            border_width=0 if options.border is None else 2,
        )
        lines.append(indent(legend, left_margin))

    return lines


def generate_body_raw_elements(
    series: MultiSeries, options: Options
) -> tuple[str, list[str], NDArray]:
    """
    Generates the x-axis labels, y-axis labels, and the pixel character matrix.
    """
    # Prepare y axis labels
    y_axis_labels = [""] * options.height
    if options.y_labels and options.y_categorical_labels is not None:
        pixels_per_row = {
            CharacterSet.ASCII: 1,
            CharacterSet.BLOCK: 2,
            CharacterSet.BRAILLE: 4,
        }
        y_axis_labels = categorical.vertical_labels(
            options.y_categorical_labels,
            options.y_min,
            options.y_max,
            options.height,
            pixels_per_row[options.character_set],
            bars=options._bar_orientation == "horizontal",
        )
        if options.line_length_hard_cap is not None:
            # Leave at least half of the usable width for the plot.
            border_width = 0 if options.border is None else 2
            budget = (options.line_length_hard_cap - border_width - 1) // 2
            y_axis_labels = [
                categorical.shorten(label, budget) for label in y_axis_labels
            ]
    elif options.y_labels:
        label_fn = (
            partial(datetime_labels, timezone=series.y_timezone)
            if series.y_is_time_series
            else extended_talbot_labels
        )
        y_axis_label_set = label_fn(
            x_min=options.y_min,
            x_max=options.y_max,
            available_space=options.height,
            unit=options.y_unit,
            unit_scaling=options.y_unit_scaling,
            log=options.y_as_log,
            vertical_direction=True,
        )  # type: ignore
        if y_axis_label_set is not None:
            y_axis_labels = y_axis_label_set.render()

    # Observe line_length_hard_cap
    if options.line_length_hard_cap is not None:
        options.reset_width()
        max_y_label_length = max(map(categorical.display_width, y_axis_labels))
        label_width = 1 + max_y_label_length if max_y_label_length else 0
        border_width = 0 if options.border is None else 2
        options.width = min(
            options.width, options.line_length_hard_cap - border_width - label_width
        )
        if options.width < 1:
            raise ValueError("`width` must be greater than zero.")

    # Prepare x axis labels
    x_axis_labels = ""
    if options.x_labels and options.x_categorical_labels is not None:
        x_axis_labels = categorical.horizontal_labels(
            options.x_categorical_labels,
            options.x_min,
            options.x_max,
            options.width,
            0 if options.border is None else 1,
        )
    elif options.x_labels:
        label_fn = (
            partial(datetime_labels, timezone=series.x_timezone)
            if series.x_is_time_series
            else extended_talbot_labels
        )
        x_axis_label_set = label_fn(
            x_min=options.x_min,
            x_max=options.x_max,
            available_space=options.width,
            unit=options.x_unit,
            unit_scaling=options.x_unit_scaling,
            log=options.x_as_log,
            vertical_direction=False,
            left_margin=0 if options.border is None else 1,
        )  # type: ignore
        if x_axis_label_set is not None:
            x_axis_labels = x_axis_label_set.render()[0]

    # Prepare graph surface
    pixel_character_matrix = layer_assembly.assemble_scatter_plot(
        xs=series.xs, ys=series.ys, options=options
    )

    return (x_axis_labels, y_axis_labels, pixel_character_matrix)
