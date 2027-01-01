import numpy as np
import pytest

from uniplot import (
    bar,
    bar_to_string,
    barlist,
    barlist_to_string,
    plot_gen,
    plot_to_string,
)


def test_grouped_bars(capsys):
    values = [[2, 0, None], [1, -2, 2]]
    options = {
        "character_set": "ascii",
        "width": 36,
        "height": 5,
        "y_labels": False,
        "y_gridlines": [],
        "color": False,
        "x_categorical_labels": ["A", "B", "C"],
    }
    result = bar_to_string(values, **options)
    assert result.splitlines()[1:6] == [
        "│  ++++                         xxxx │",
        "│  ++++ xxxx                    xxxx │",
        "│  ++++ xxxx        xxxx        xxxx │",
        "│                   xxxx             │",
        "│                   xxxx             │",
    ]
    assert result.splitlines()[-1] == "       A           B           C"
    bar(values, **options)
    assert capsys.readouterr().out == result + "\n"


def test_empty_slots_and_width():
    kwargs = {
        "border": None,
        "y_gridlines": [],
        "y_labels": False,
        "x_labels": False,
        "height": 3,
        "width": 20,
    }
    assert not bar_to_string([0, np.nan, None], **kwargs).strip()
    small = bar_to_string([3], bar_width=0.3, **kwargs)
    large = bar_to_string([3], bar_width=1, **kwargs)
    assert 0 < small.count("█") < large.count("█")
    assert bar_to_string([1, 2]).splitlines()[-1].split() == ["1", "2"]


@pytest.mark.parametrize(
    "values,kwargs",
    [
        ([], {}),
        ([[1], [2, 3]], {}),
        ([1], {"x_categorical_labels": ["a", "b"]}),
        ([1], {"bar_width": 0}),
        ([1], {"bar_width": 1.1}),
        ([np.inf], {}),
        ([1], {"y_as_log": True}),
        ([1], {"xs": [2]}),
    ],
)
def test_invalid_bars(values, kwargs):
    with pytest.raises(ValueError):
        bar_to_string(values, **kwargs)


def test_categories_follow_view():
    p = plot_gen(
        ys=[1, 2, 3, 4],
        x_categorical_labels=list("ABCD"),
        width=20,
        border=None,
        lines=True,
    )
    assert p.to_string().splitlines()[-1] == "  A    B    C    D"
    p.set_data(x_min=1.5, x_max=5.5)
    assert p.to_string().splitlines()[-1] == "  B    C    D"
    p.set_data(x_min=2.5, x_max=3.5)
    assert p.to_string().splitlines()[-1].strip() == "C"


def test_categorical_truncation():
    opts = {
        "x_categorical_labels": ["January", "February", "March", "April"],
        "y_labels": False,
    }
    assert (
        bar_to_string([1] * 4, width=20, **opts).splitlines()[-1]
        == " Jan… Feb… Mar… Apr…"
    )
    assert plot_to_string([1] * 4, width=4, **opts).splitlines()[-1].count("…") == 2
    with pytest.raises(ValueError, match="Omit xs"):
        plot_to_string([1] * 4, xs=[1, 2, 3, 4], **opts)


@pytest.mark.parametrize("charset", ["ascii", "block", "braille"])
def test_y_categories_align_with_points(charset):
    rows = plot_to_string(
        [1, 2, 3, 4],
        y_categorical_labels=list("abcd"),
        height=8,
        character_set=charset,
        x_labels=False,
    ).splitlines()[1:-1]
    assert [
        row.split("│")[-1].strip() for row in rows if row.split("│")[1].strip()
    ] == list("dcba")


def test_bar_view_keeps_original_categories():
    result = bar_to_string(
        [1, 2, 3, 4],
        list("ABCD"),
        x_min=1.5,
        x_max=3.5,
        width=20,
        height=4,
        y_labels=False,
        border=None,
    )
    assert result.splitlines()[-1] == "     B         C"


def test_category_width_limit():
    result = plot_to_string(
        [1, 2],
        x_categorical_labels=["東京駅", "大阪駅"],
        y_categorical_labels=["long category", "short"],
        height=4,
        line_length_hard_cap=18,
    )
    assert "long c…" in result
    assert result.splitlines()[-1].split() == ["東…", "大…"]


def test_left_category_labels_align_by_terminal_width():
    options = {
        "ys": [1, 2],
        "x_categorical_labels": ["A", "B"],
        "y_categorical_labels": ["Tokyo", "東京都"],
        "title": "Cities",
        "height": 5,
        "line_length_hard_cap": 22,
    }
    left = plot_to_string(**options, y_labels_placement="left").splitlines()
    right = plot_to_string(**options, y_labels_placement="right").splitlines()
    # Three double-width characters plus one separator take seven columns.
    assert left[0] == " " * 7 + right[0]
    assert left[-1] == " " * 7 + right[-1]
    assert left[1].startswith("       ┌")
    assert left[3].startswith("東京都 │")
    assert left[5].startswith(" Tokyo │")


def test_label_visibility_is_independent_of_category_positions():
    p = plot_gen(
        ys=[1, 2],
        x_categorical_labels=["apples", "oranges"],
        y_categorical_labels=["low", "high"],
        width=24,
        height=4,
    )
    shown = p.to_string().splitlines()
    p.set_data(x_labels=False, y_labels=False)
    hidden = p.to_string().splitlines()
    assert shown[-1].split() == ["apples", "oranges"]
    assert [line[:26] for line in shown[:-1]] == hidden
    assert (p.options.x_min, p.options.x_max) == (0.5, 2.5)
    assert (p.options.y_min, p.options.y_max) == (0.5, 2.5)


@pytest.mark.parametrize("axis", ["x", "y"])
def test_label_switches_require_booleans(axis):
    with pytest.raises(TypeError, match=f"{axis}_categorical_labels"):
        plot_to_string([1], **{f"{axis}_labels": ["A"]})


@pytest.mark.parametrize("width", [59, 60, 61])
def test_even_bar_spacing_after_width_limit(width):
    chart = bar_to_string(
        [[1, 2, 3], [1, 3, 2], [4, 2, 1]],
        x_categorical_labels=["apples", "oranges", "bananas"],
        width=80,
        line_length_hard_cap=width + 2,
        y_gridlines=[],
        y_labels=False,
        color=False,
    )
    # Count both halves of each block character on the lowest row.
    cells = {" ": "  ", "█": "##", "▐": " #", "▌": "# "}
    pixels = "".join(cells[c] for c in chart.splitlines()[-3][1:-1])
    assert len(pixels) == 2 * width
    bars = pixels.split()
    assert len(bars) == 9
    assert len(set(bars)) == 1
    gaps = [len(gap) for gap in pixels.strip().split(bars[0])[1:-1]]
    assert gaps[0] == gaps[1] == gaps[3] == gaps[4] == gaps[6] == gaps[7] > 0
    assert min(gaps[2], gaps[5]) > gaps[0]
    assert abs(gaps[2] - gaps[5]) <= 1
    if width == 60:
        assert gaps[2] == gaps[5]


def test_bar_layout_recovers_after_resize_and_zoom():
    chart = plot_gen(
        ys=[[3], [2], [1]],
        _bar_width=0.8,
        character_set="ascii",
        width=5,
        height=3,
        border=None,
        color=False,
        x_labels=False,
        y_labels=False,
    )
    aligned = chart.to_string()
    assert aligned.splitlines()[-1] == "+ x o"
    assert chart.to_string(max_width=3).splitlines()[-1] == "+xo"
    assert chart.to_string(max_width=1).splitlines()[-1] == "o"
    assert chart.to_string() == aligned

    chart.set_data(x_min=-1.5, x_max=3.5)
    assert chart.to_string().splitlines()[-1] == "  o  "
    chart.reset_view()
    assert chart.to_string() == aligned


def test_narrow_bar_width_keeps_fractional_group_centered():
    rows = bar_to_string(
        [[3], [2], [1]],
        bar_width=0.02,
        width=21,
        height=3,
        border=None,
        color=False,
        character_set="ascii",
        x_labels=False,
        y_labels=False,
    ).splitlines()
    assert all(row[:10] == row[11:] == " " * 10 for row in rows)
    assert rows[0][10] == "+"
    assert rows[-1][10] == "o"


@pytest.mark.parametrize("charset", ["ascii", "block", "braille"])
@pytest.mark.parametrize("width", [1, 3])
def test_subpixel_bars_preserve_outer_peaks_and_empty_category(charset, width):
    rows = bar_to_string(
        [[3, None, None], [None, None, None], [None, None, -3]],
        character_set=charset,
        width=width,
        height=4,
        border=None,
        color=False,
        x_labels=False,
        y_labels=False,
    ).splitlines()
    assert all(len(row) == width for row in rows)
    assert rows[0][0] != " "
    assert rows[-1][-1] != " "
    if width == 3:
        assert all(row[1] == " " for row in rows)


@pytest.mark.parametrize(
    ("charset", "pixel"), [("ascii", "+"), ("block", "█"), ("braille", "⣿")]
)
def test_barlist_matches_horizontal_plot(capsys, charset, pixel):
    values = [4, 2, None, 0, 4]
    labels = ["one", "two", "three", "four", "five"]
    options = {"width": 8, "character_set": charset}
    chart = barlist_to_string(values, labels, **options)
    assert chart == bar_to_string(
        values,
        orientation="horizontal",
        y_categorical_labels=labels,
        height=5,
        bar_width=1,
        border=None,
        x_labels=False,
        y_labels_placement="left",
        **options,
    )
    rows = chart.splitlines()
    assert len(rows) == len(values)
    assert [row[:5].strip() for row in rows] == labels
    assert rows[0][6:] == rows[-1][6:] == pixel * 8
    assert rows[1][6:].startswith(pixel * 4)
    assert not rows[2][6:].strip() and not rows[3][6:].strip()
    barlist(values, labels, **options)
    assert capsys.readouterr().out == chart + "\n"


def test_barlist_negative_and_missing_values():
    rows = barlist_to_string(
        np.array([-2, 0, 2]), width=9, character_set="ascii"
    ).splitlines()
    assert rows[0].startswith("1 +") and rows[0].endswith("    ")
    assert rows[1].strip() == "2"
    assert rows[2].startswith("3     ") and rows[2].endswith("+")
    assert barlist_to_string([None, None], width=3).splitlines() == ["1    ", "2    "]


def test_grouped_horizontal_series_order_and_colors():
    values = [[2, 4], [3, 1]]
    options = {
        "orientation": "horizontal",
        "y_categorical_labels": ["A", "B"],
        "width": 8,
        "height": 10,
        "border": None,
        "character_set": "ascii",
        "x_labels": False,
    }
    rows = bar_to_string(values, color=False, **options).splitlines()
    assert [row.rstrip() for row in rows] == [
        "++++",
        "++++",
        "         A",
        "xxxxxx",
        "xxxxxx",
        "++++++++",
        "++++++++",
        "         B",
        "xx",
        "xx",
    ]
    colored = bar_to_string(
        values, color=["red", "green"], legend_labels=["first", "second"], **options
    )
    assert "first" in colored and "second" in colored
    assert colored.splitlines()[0].startswith("\x1b[")
    assert (
        colored.splitlines()[0].split("m")[0] != colored.splitlines()[3].split("m")[0]
    )


def test_horizontal_view_uses_display_axes():
    chart = barlist_to_string(
        [3, 2, 1],
        ["A", "B", "C"],
        height=2,
        width=10,
        y_min=0.5,
        y_max=2.5,
        x_min=1.5,
        x_max=2.5,
        character_set="ascii",
    )
    first, second = chart.splitlines()
    assert first.startswith("B +") and first.endswith("    ")
    assert second.strip() == "C"


def test_barlist_width_limit_and_overrides():
    chart = barlist_to_string(
        [2, 1],
        y_categorical_labels=["alpha", "beta"],
        width=80,
        line_length_hard_cap=18,
        border="rounded",
        title="Totals",
    )
    assert "Totals" in chart
    assert "╭" in chart
    assert max(map(len, chart.splitlines())) == 18


def test_invalid_horizontal_options():
    with pytest.raises(ValueError, match="orientation"):
        bar_to_string([1], orientation="diagonal")
    with pytest.raises(ValueError, match="y_categorical_labels"):
        bar_to_string([1, 2], orientation="horizontal", y_categorical_labels=["one"])
    with pytest.raises(ValueError, match="labels"):
        barlist_to_string([1], ["a"], y_categorical_labels=["b"])


@pytest.mark.parametrize(
    ("charset", "symbol"), [("ascii", "+"), ("block", "█"), ("braille", "⣿")]
)
def test_proportional_bar_lengths(charset, symbol):
    rows = barlist_to_string(
        [0, 1, 2, 3, 4], width=8, character_set=charset, y_labels=False
    ).splitlines()
    assert rows == [(symbol * n).ljust(8) for n in (0, 2, 4, 6, 8)]
    rows = barlist_to_string(
        [-2, -1, 0, 1, 2], width=8, character_set=charset, y_labels=False
    ).splitlines()
    assert rows == [
        symbol * 4 + " " * 4,
        "  " + symbol * 2 + " " * 4,
        " " * 8,
        " " * 4 + symbol * 2 + "  ",
        " " * 4 + symbol * 4,
    ]


def test_vertical_bar_lengths():
    rows = bar_to_string(
        [1, 2, 3, 4],
        width=4,
        height=8,
        bar_width=1,
        border=None,
        x_labels=False,
        y_labels=False,
        character_set="ascii",
    ).splitlines()
    assert rows == ["   +"] * 2 + ["  ++"] * 2 + [" +++"] * 2 + ["++++"] * 2


@pytest.mark.parametrize("sign", [-1, 1])
def test_bar_just_touching_view_has_no_length(sign):
    low, high = sorted((sign, 2 * sign))
    rows = barlist_to_string(
        [sign, sign * 1.001, 3 * sign],
        width=8,
        x_min=low,
        x_max=high,
        character_set="ascii",
        y_labels=False,
    ).splitlines()
    assert [row.count("+") for row in rows] == [0, 1, 8]


@pytest.mark.parametrize("charset", ["ascii", "block", "braille"])
def test_bar_labels_with_extra_row(charset):
    rows = barlist_to_string(
        [1, 2, 3], ["A", "B", "C"], height=4, width=10, character_set=charset
    ).splitlines()
    assert [row[0] for row in rows if row[0] != " "] == list("ABC")
    assert all(row[2:].strip() for row in rows if row[0] != " ")


def test_ascii_marks_cycle_independently_of_series_colors():
    rows = barlist_to_string(
        [[1]] * 7,
        width=2,
        character_set="ascii",
        force_ascii_characters=["A", "B"],
        y_labels=False,
        color=["red", False, "blue"],
    ).splitlines()
    assert rows[0] == "\x1b[31mA\x1b[0m" * 2
    assert rows[1] == "BB"
    assert rows[2] == "\x1b[34mA\x1b[0m" * 2
    assert rows[3] == "\x1b[31mB\x1b[0m" * 2
    assert rows[6] == rows[0]


def test_compact_chart_text_respects_width_cap():
    rows = barlist_to_string(
        [2, 1],
        ["abcdefghij", "z"],
        title="A long chart title",
        legend_labels=["Quarterly sales"],
        line_length_hard_cap=16,
    ).splitlines()
    assert len(rows) == 4
    assert all(len(row) <= 16 for row in rows)
    assert rows[0].endswith("…") and rows[-1].endswith("…")


def test_imported_labels_stay_on_one_line():
    rows = barlist_to_string(
        [1, 2], ["North\r\nwest", "South\teast"], width=4, title=""
    ).splitlines()
    assert len(rows) == 2
    assert rows[0].startswith("North west ")
    assert rows[1].startswith("South east ")


def test_barlist_validation():
    with pytest.raises(ValueError, match="equal lengths"):
        barlist_to_string([[1], [2, 3]])
    with pytest.raises(ValueError, match="force_ascii_characters"):
        barlist_to_string([1], character_set="ascii", force_ascii_characters=[])
    with pytest.raises(ValueError, match="minima"):
        barlist_to_string([1], x_min=2, x_max=1)
    with pytest.raises(ValueError, match="width"):
        barlist_to_string([1], width=0)


def test_asymmetric_range_has_consistent_zero_boundary():
    negative, positive = barlist_to_string(
        [-1, 2], width=12, character_set="ascii", y_labels=False
    ).splitlines()
    assert negative == "++++        "
    assert positive == "    ++++++++"
