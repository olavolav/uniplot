from functools import lru_cache
from typing import Final

import numpy as np
from numpy.typing import NDArray

from uniplot.axis_labels.label_set import LEFT_MARGIN_FOR_HORIZONTAL_AXIS, LabelSet

# Preference-ordered list of "nice" numbers
Q_VALUES: Final = [1, 5, 2, 2.5, 4, 3]
# Weights to be able to combine the different scores
WEIGHTS: Final = np.array([0.4, 0.25, 0.3, 0.5])
# The "depth" of the search
MAX_SKIP_AMOUNT: Final = 9


@lru_cache(maxsize=512)
def extended_talbot_labels(
    x_min: float,
    x_max: float,
    available_space: int,
    vertical_direction: bool = False,
    unit: str = "",
    unit_scaling: str = "",
    log: bool = False,
    verbose: bool = False,
    left_margin: int = LEFT_MARGIN_FOR_HORIZONTAL_AXIS,
) -> LabelSet | None:
    """
    The following is based on the paper Talbot, J., Lin, S. & Hanrahan, P. An
    Extension of Wilkinson’s Algorithm for Positioning Tick Labels on Axes.
    IEEE T Vis Comput Gr 16, 1036–1043 (2010). We have further exteded the
    algorithm to account for the discrete nature of terminal output.
    """
    result: LabelSet | None = None
    best_score: float = -2.0

    data_range: float = x_max - x_min
    base_exponent = int(np.log10(data_range))
    # When at least two powers of ten fit, use whole decades. A "nice"
    # fractional exponent such as 2.5 otherwise produces an awkward tick at 316.
    whole_decades = log and np.floor(x_max) - np.ceil(x_min) >= 1

    preferred_nr_labels = _compute_preferred_number_of_labels(
        available_space, vertical_direction
    )

    for exponent in [base_exponent, base_exponent - 1, base_exponent - 2]:
        # Find closest "zero" and thus the start of the label generation
        f = x_min / 10 ** (exponent + 1)
        label_start = np.floor(f) * 10 ** (exponent + 1)

        # j is the "skip amount"
        for j in range(1, MAX_SKIP_AMOUNT + 1):
            # i is the index of the currently selected "nice" number q
            for i, q in enumerate(Q_VALUES):
                step_size = q * j

                labels = np.arange(
                    label_start,
                    stop=x_max,
                    step=step_size * 10**exponent,
                )
                # Crop labels
                labels = labels[(labels >= x_min) & (labels <= x_max)]
                if len(labels) < 2:
                    continue
                if whole_decades:
                    rounded_labels = np.round(labels)
                    if not np.allclose(labels, rounded_labels, rtol=0, atol=1e-10):
                        continue
                    labels = rounded_labels

                simplicity = _compute_simplicity_score(labels, i, j)
                coverage = _compute_coverage_score(labels, x_min, x_max)
                density = _compute_density_score(labels, preferred_nr_labels)

                score_approx = np.dot(
                    np.array([simplicity, coverage, density, 1]), WEIGHTS
                )
                if (result is not None) and (score_approx < best_score):
                    # The current set cannot be better than the currently best set
                    continue

                # Generate `LabelSet` instance to compute remaining scores
                current_set = LabelSet(
                    labels,
                    x_min=x_min,
                    x_max=x_max,
                    available_space=available_space,
                    unit=unit,
                    unit_scaling=unit_scaling,
                    log=log,
                    vertical_direction=vertical_direction,
                    left_margin=left_margin,
                )

                if current_set.compute_if_render_does_overlap():
                    continue

                grid_alignment = int(current_set.compute_if_spacing_is_regular())

                score = np.dot(
                    np.array([simplicity, coverage, density, grid_alignment]),
                    WEIGHTS,
                )
                if verbose:
                    print(
                        f"Testing labels: {labels}",
                        f" => simplicity = {simplicity}, coverage = {coverage},",
                        f" density = {density}, grid_alignment => "
                        f"{grid_alignment}, score = {score}",
                    )
                if score > best_score:
                    if verbose:
                        print("=> New best score 😀")
                    best_score = score
                    result = current_set

    return result


###########
# private #
###########


def _compute_preferred_number_of_labels(
    available_space: int, vertical_direction: bool
) -> int:
    """
    Compute an estimate for the preferred number of labels.
    """
    # For horizontal direction (x axis)
    preferred_number_of_labels = int(available_space / 15)

    if vertical_direction:
        # for y axis
        preferred_number_of_labels = int(available_space / 5.6)

    return max(2, min(20, preferred_number_of_labels))


def _compute_simplicity_score(labels: NDArray, i: int, j: int) -> float:
    """
    Simplicity score according to Talbot.
    """
    # Indicator variable that is one if zero is part of the labels, and zero otherwise
    # NOTE It might make sense to extend this to all gridline values, plus zero
    v = int(any(abs(label) < 1e-6 for label in labels))
    return 1 - (i - 1) / (len(Q_VALUES) - 1) - j + v


def _compute_coverage_score(labels: NDArray, x_min: float, x_max: float) -> float:
    """
    Coverage score according to Talbot.
    """
    return 1 - 5 * ((x_max - labels[-1]) ** 2 + (x_min - labels[0]) ** 2) / (
        (x_max - x_min) ** 2
    )


def _compute_density_score(labels: NDArray, preferred_nr: int) -> float:
    """
    Density score according to Talbot.
    """
    return 1 - max(len(labels) / preferred_nr, preferred_nr / len(labels))
