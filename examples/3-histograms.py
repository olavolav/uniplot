import math

from uniplot import bar, histogram

# Set up y axis valus based on two different shifted sine waves
ys = [
    [math.sin(i / (10 + i / 50)) - math.sin(i / 100) for i in range(1000)],
    [math.sin(i / (10 + i / 50)) - math.sin(i / 100) - 1 for i in range(900)],
]

# Plotting the histograms
histogram(
    ys, title="Histograms of the above", legend_labels=["Wave", "Wave with offset of 1"]
)

ys = [[1, 2, 3], [1, 3, 2], [4, 2, 1], [1, 1, 1], [1, 1, 1], [1, 1, 1]]
bar(
    ys,
    x_categorical_labels=["apples", "oranges", "bananas"],
    legend_labels=["size", "taste", "crunchyness"],
    character_set="\
block",
    y_unit="/5 stars",
)
