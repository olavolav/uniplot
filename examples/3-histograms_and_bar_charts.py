"""Compare distributions with histograms and categories with bar charts."""

import math

from uniplot import bar, barlist, histogram

# A histogram counts how many samples fall into each bin.
wave = [math.sin(i / (10 + i / 50)) - math.sin(i / 100) for i in range(1000)]
histogram(
    [wave, [value - 1 for value in wave]],
    title="Distribution of wave amplitudes",
    legend_labels=["Original", "Shifted down by 1"],
    height=8,
)

# Each series contributes one bar to each group.
fruit = ["Apples", "Oranges", "Bananas", "Pears"]
last_week = [32, 40, 24, 16]
this_week = [48, 28, 32, 12]
print()
bar(
    [last_week, this_week],
    x_categorical_labels=fruit,
    legend_labels=["Last week", "This week"],
    title="Fruit sales",
    y_unit=" kg",
    height=8,
)

# With horizontal bars, losses extend left of zero and gains extend right.
print()
bar(
    [new - old for new, old in zip(this_week, last_week)],
    orientation="horizontal",
    y_categorical_labels=fruit,
    y_labels_placement="left",
    bar_width=0.5,
    character_set="ascii",
    force_ascii_characters=["#"],
    x_min=-16,
    x_max=16,
    x_gridlines=[0],
    x_unit=" kg",
    title="Change in sales",
    width=48,
    height=8,
)

# A compact bar list automatically uses one terminal row per fruit.
print()
barlist(
    this_week, fruit, title="Sales this week (kg)", width=36, character_set="braille"
)
