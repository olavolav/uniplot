import numpy as np
import pytest

from uniplot import bar, bar_to_string


def test_bar_prints_string_result(capsys):
    options = {"width": 10, "title": "Usage", "color": ["green"], "x_unit": " kB"}
    bar([1, 2], ["a", "b"], **options)

    expected = bar_to_string([1, 2], ["a", "b"], **options)
    assert capsys.readouterr().out == expected + "\n"


def test_bars_are_proportional_and_columns_are_aligned():
    output = bar_to_string([8, 4, 0], ["long", "b", ""], width=8)

    assert output.splitlines() == [
        "long ████████ 8",
        "b    ████     4",
        "              0",
    ]


@pytest.mark.parametrize(
    "character_set,value,expected",
    [
        ("block", 9, "█▏"),
        ("block", 12, "█▌"),
        ("block", 15, "█▉"),
        ("block", 16, "██"),
        ("braille", 12, "⣿⡇"),
        ("braille", 16, "⣿⣿"),
        ("ascii", 8, "+ "),
        ("ascii", 16, "++"),
    ],
)
def test_bar_resolution_of_character_sets(character_set, value, expected):
    output = bar_to_string([value, 16], ["", ""], width=2, character_set=character_set)

    assert output.splitlines()[0] == f" {expected} {value:2}"


@pytest.mark.parametrize(
    "character_set,expected", [("block", "▏"), ("braille", "⡇"), ("ascii", "+")]
)
def test_small_positive_values_stay_visible(character_set, expected):
    output = bar_to_string(
        [1, 100_000], ["a", "b"], width=5, character_set=character_set
    )

    assert output.splitlines()[0] == f"a {expected}           1"


@pytest.mark.parametrize("missing", [None, float("nan")])
def test_missing_values_have_neither_bar_nor_number(missing):
    output = bar_to_string([missing, 2], ["a", "b"], width=4, x_unit="%")

    assert output.splitlines() == ["a", "b ████ 2%"]


@pytest.mark.parametrize("values,expected", [([0, 0], "a      0"), ([None] * 2, "a")])
def test_all_values_zero_or_missing(values, expected):
    assert bar_to_string(values, ["a", "b"], width=4).splitlines()[0] == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (412, "412"),
        (1234567, "1,234,567"),
        (1234.6, "1,235"),
        (17.25, "17.25"),
        (0.1 + 0.2, "0.3"),
        (2 / 3, "0.6667"),
        (0.00012345, "0.0001234"),
        (99.99999, "100"),
    ],
)
def test_value_format(value, expected):
    assert bar_to_string([value], ["a"], width=1) == f"a █ {expected}"


def test_empty_input():
    assert bar_to_string([], []) == ""


def test_title_is_centered():
    assert bar_to_string([1], ["a"], width=6, title="abcd").splitlines() == [
        "   abcd",
        "a ██████ 1",
    ]


def test_no_color_by_default():
    assert "\033" not in bar_to_string([1, 2], ["a", "b"])


def test_colors_cycle_and_apply_to_bars_only():
    output = bar_to_string([2, 1, 2], list("abc"), width=2, color=["red", "blue"])

    assert output.splitlines() == [
        "a \033[31m██\033[0m 2",
        "b \033[34m█\033[0m  1",
        "c \033[31m██\033[0m 2",
    ]


@pytest.mark.parametrize("color", [True, "tableau"])
def test_color_themes(color):
    assert "\033[" in bar_to_string([1, 2], ["a", "b"], color=color)


def test_numpy_input_and_non_string_labels():
    output = bar_to_string(np.array([1, 2]), np.array([2024, 2025]), width=2)

    assert output.splitlines() == ["2024 █  1", "2025 ██ 2"]


@pytest.mark.parametrize(
    "values,labels,options,message",
    [
        ([1, 2], ["a"], {}, "same length"),
        ([[1, 2], [3, 4]], ["a", "b"], {}, "one-dimensional"),
        ([1, -2], ["a", "b"], {}, "negative or infinite"),
        ([1, float("inf")], ["a", "b"], {}, "negative or infinite"),
        ([1], ["a"], {"width": 0}, "width"),
        ([1], ["a"], {"character_set": "unknown"}, "character_set"),
    ],
)
def test_invalid_input(values, labels, options, message):
    with pytest.raises(ValueError, match=message):
        bar_to_string(values, labels, **options)
