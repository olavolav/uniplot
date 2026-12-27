import numpy as np
import pytest

from uniplot.axis_labels.extended_talbot_labels import extended_talbot_labels


@pytest.mark.parametrize("unit_scaling", ["", "si"])
@pytest.mark.parametrize("vertical_direction", [False, True])
@pytest.mark.parametrize("offset", [0, -6])
def test_log_ticks_use_whole_decades(unit_scaling, vertical_direction, offset):
    ls = extended_talbot_labels(
        x_min=np.log10(270) + offset,
        x_max=np.log10(1295414) + offset,
        available_space=17 if vertical_direction else 60,
        vertical_direction=vertical_direction,
        unit_scaling=unit_scaling,
        log=True,
    )
    assert ls is not None
    assert len(ls.labels) >= 2
    assert np.array_equal(ls.labels, np.round(ls.labels))
    assert not ls.compute_if_render_does_overlap()


def test_log_ticks_allow_fractional_exponents_in_narrow_ranges():
    ls = extended_talbot_labels(
        x_min=2.4,
        x_max=2.8,
        available_space=17,
        vertical_direction=True,
        unit_scaling="si",
        log=True,
    )
    assert ls is not None
    assert len(ls.labels) >= 2
    assert np.all((ls.labels >= 2.4) & (ls.labels <= 2.8))
    assert not ls.compute_if_render_does_overlap()


def test_simple_labeling_case():
    ls = extended_talbot_labels(
        x_min=-0.5, x_max=2.5, available_space=40, vertical_direction=False
    )
    assert ls is not None
    assert 0.0 in ls.labels


def test_typical_labeling_case_with_small_range():
    """
    This is the result when plotting [1, 2, 3] using the default settings. We are testing both axis here.
    """
    ls = extended_talbot_labels(
        x_min=0.97, x_max=3.03, available_space=60, vertical_direction=False
    )
    assert ls is not None
    assert np.array_equal(ls.labels, [1.0, 2.0, 3.0])

    ls = extended_talbot_labels(
        x_min=0.97, x_max=3.03, available_space=17, vertical_direction=True
    )
    assert ls is not None
    assert np.array_equal(ls.labels, [1.0, 2.0, 3.0])


def test_vertical_labelling_case_of_some_konux_displacement_data():
    ls = extended_talbot_labels(
        x_min=-0.1089490667533125,
        x_max=1.1452251006076242,
        available_space=17,
        vertical_direction=True,
    )
    assert ls is not None
    assert 2 <= len(ls.labels) < 5


def test_weird_offset_case1():
    ls = extended_talbot_labels(
        x_min=0.14,
        x_max=1.9,
        available_space=60,
        vertical_direction=False,
        verbose=True,
    )
    assert np.array_equal(ls.labels, [0.5, 1.0, 1.5])


def test_weird_offset_case2():
    ls = extended_talbot_labels(
        x_min=-1.846526999372103,
        x_max=-0.1651564799721942,
        available_space=17,
        vertical_direction=True,
        verbose=True,
    )
    assert np.array_equal(ls.labels, [-1.5, -1.0, -0.5])
