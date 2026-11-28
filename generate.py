"""Regenerate the hand-built scenario as portable CSV files."""
import csv
import sys
from pathlib import Path


TASKS = {
    "A01": ((2, "start"), (6, "close")),
    "A02": ((2, "start"), (7, "close")),
    "A03": ((3, "start"), (8, "close")),
    "A04": ((3, "start"), (4, "request"), (18, "answer"), (19, "close")),
    "A05": ((6, "start"), (8, "request")),
    "A06": ((7, "start"), (12, "close")),
    "B01": ((9, "start"), (10, "close")),
    "B02": ((9, "start"), (11, "close")),
    "B03": ((10, "start"), (11, "close")),
    "B04": ((12, "start"), (13, "close")),
    "B05": ((13, "start"), (15, "close")),
    "B06": ((10, "start"), (11, "request")),
    "B07": ((12, "start"), (13, "request")),
    "B08": ((10, "start"), (11, "request"), (13, "answer"), (16, "close")),
}

BLOCKS = (
    ("A04", "DEV-01", 5, 12),
    ("A04", "DEV-02", 7, 18),
    ("B06", "DEV-02", 11, None),
    ("B06", "DEV-03", 12, None),
    ("B07", "DEV-04", 13, None),
    ("B08", "DEV-05", 11, 13),
)


def day(number):
    return f"2026-11-{number:02d}" if number is not None else ""


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main(directory):
    directory.mkdir(parents=True, exist_ok=True)
    write_csv(
        directory / "analysis.csv",
        ("task", "day", "event"),
        ((task, day(date), event) for task, events in TASKS.items() for date, event in events),
    )
    write_csv(
        directory / "blocks.csv",
        ("task", "development", "start", "end"),
        ((task, development, day(start), day(end)) for task, development, start, end in BLOCKS),
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
