"""Download the available PyPI history from ClickPy using only the standard library.

Run from the repository root:
    python3 scripts/download_pypi_history.py
    python3 scripts/download_pypi_history.py requests --output requests.csv

The default output is beside this script, ready for plot_pypi_history.py.
Each run replaces the CSV with the full available history. Counts are ClickPy's
unfiltered daily totals; they may differ from other statistics providers.
Today's partial UTC day is excluded, and the source may lag behind PyPI.
Source and public access: https://github.com/ClickHouse/clickpy#public-instance
"""

import argparse
import csv
import json
import re
import tempfile
from datetime import date
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


def download_history(package: str) -> list[tuple[str, int]]:
    query = """
        SELECT date, sum(count) AS daily_downloads
        FROM pypi.pypi_downloads_per_day
        WHERE project = {package:String} AND date < toDate(now('UTC'))
        GROUP BY date
        ORDER BY date
        FORMAT JSON
    """
    parameters = urlencode({"user": "demo", "param_package": package, "query": query})
    with urlopen(
        f"https://sql-clickhouse.clickhouse.com/?{parameters}", timeout=120
    ) as response:
        data = json.load(response)
    rows = []
    for row in data["data"]:
        day = date.fromisoformat(row["date"]).isoformat()
        downloads = int(row["daily_downloads"])
        if downloads < 0:
            raise ValueError(f"Negative download count for {day}")
        rows.append((day, downloads))
    if not rows:
        raise ValueError(f"No download history found for {package!r}")
    return sorted(rows)


def write_history(rows: list[tuple[str, int]], output: Path) -> None:
    # Replace only after the complete CSV has been written successfully.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=output.parent, delete=False
        ) as file:
            temporary = Path(file.name)
            writer = csv.writer(file)
            writer.writerow(["date", "daily_downloads", "cumulative_downloads"])
            cumulative = 0
            for day, downloads in rows:
                cumulative += downloads
                writer.writerow([day, downloads, cumulative])
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", nargs="?", default="uniplot")
    parser.add_argument(
        "--output", type=Path, help="CSV destination (replaced on success)"
    )
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", args.package):
        parser.error("Invalid PyPI package name")
    package = re.sub(r"[-_.]+", "-", args.package).lower()
    output = args.output or Path(__file__).with_name(f"{package}_download_history.csv")
    try:
        rows = download_history(package)
        write_history(rows, output)
    except (OSError, URLError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Could not download history: {error}\n")
    print(f"Wrote {len(rows)} days ({rows[0][0]} to {rows[-1][0]}) to {output}")


if __name__ == "__main__":
    main()
