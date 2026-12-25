import pandas as pd

from uniplot import plot

CSV_FILE = "uniplot_download_history.csv"

data = pd.read_csv(CSV_FILE)

plot(
    title="uniplot daily downloads",
    xs=data["date"],
    ys=data["daily_downloads"],
    lines=True,
    fill=[0],
    color=True,
    x_gridlines=[],
    y_gridlines=[],
    character_set="braille",
)
plot(
    title="uniplot cumulative downloads",
    xs=data["date"],
    ys=data["cumulative_downloads"],
    lines=True,
    fill=[0],
    color=True,
    x_gridlines=[],
    y_gridlines=[],
    character_set="braille",
)
plot(
    xs=data["date"],
    ys=data["cumulative_downloads"],
    lines=True,
    fill=["bottom"],
    color=True,
    x_gridlines=[],
    y_gridlines=[],
    y_as_log=True,
    y_unit_scaling="si",
    character_set="braille",
)
