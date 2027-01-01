import numpy as np
import pytest

from uniplot import bar, bar_to_string, plot_gen, plot_to_string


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
