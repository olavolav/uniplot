# Add a shortcut such that users of the library can write `from uniplot import plot`
# instead of `from uniplot.uniplot import plot`.
from uniplot.uniplot import (
    bar,
    bar_to_string,
    barlist,
    barlist_to_string,
    histogram,
    histogram_to_string,
    plot,
    plot_gen,
    plot_to_string,
    sparkline,
    sparkline_to_string,
)

__all__ = [
    "bar",
    "bar_to_string",
    "barlist",
    "barlist_to_string",
    "histogram",
    "histogram_to_string",
    "plot",
    "plot_gen",
    "plot_to_string",
    "sparkline",
    "sparkline_to_string",
]
