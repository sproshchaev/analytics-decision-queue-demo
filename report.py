"""Compare completed items and explicitly recorded decision waits."""
import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from statistics import median
from typing import Optional


@dataclass
class Task:
    started: date
    waiting_since: Optional[date] = None
    closed: Optional[date] = None
    request_seen: bool = False


def read_rows(path, fields):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != list(fields):
            raise ValueError(f"{path}: expected columns {', '.join(fields)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}:{reader.line_num}: wrong column count")
            yield (row[field] for field in fields)


def read_events(directory):
    events = []
    for task, day, action in read_rows(directory / "analysis.csv", ("task", "day", "event")):
        if not task or task != task.strip():
            raise ValueError(f"{task!r}: invalid analytical task ID")
        events.append((date.fromisoformat(day), task, action))
    return sorted(events, key=lambda event: event[0])


def read_blocks(directory, task_ids):
    for task, development, first, last in read_rows(
        directory / "blocks.csv", ("task", "development", "start", "end")
    ):
        if task not in task_ids or not development or development != development.strip():
            raise ValueError(f"{task!r}/{development!r}: unknown task or invalid development ID")
        start = date.fromisoformat(first)
        end = date.fromisoformat(last) if last else None
        if end is not None and end <= start:
            raise ValueError(f"{task}/{development}: block end must be later than start")
        yield task, development, start, end


def tasks_at(events, cutoff):
    tasks = {}
    for day, task_id, action in events:
        if day >= cutoff:
            break
        task = tasks.get(task_id)
        if action == "start" and task is None:
            tasks[task_id] = Task(day)
        elif task is None or task.closed is not None:
            raise ValueError(f"{task_id}, {day}: unexpected {action}")
        elif action == "request":
            if task.request_seen:
                raise ValueError(f"{task_id}, {day}: more than one decision request")
            task.request_seen = True
            task.waiting_since = day
        elif action == "answer" and task.waiting_since is not None:
            task.waiting_since = None
        elif action == "close" and task.waiting_since is None:
            task.closed = day
        else:
            raise ValueError(f"{task_id}, {day}: unexpected {action}")
    return tasks


def report(events, blocks, cutoff):
    period_start = cutoff - timedelta(days=7)
    tasks = tasks_at(events, cutoff)

    closed_times = [
        (task.closed - task.started).days for task in tasks.values()
        if task.closed is not None and task.closed >= period_start
    ]
    open_tasks = {key: task for key, task in tasks.items() if task.closed is None}
    waiting = {key: task for key, task in open_tasks.items() if task.waiting_since is not None}

    blocked_by = defaultdict(set)
    unchecked_blocks = set()
    for task_id, development, start, end in blocks:
        if start >= cutoff or (end is not None and end < cutoff):
            continue
        if task_id in waiting:
            blocked_by[task_id].add(development)
        else:
            unchecked_blocks.add((task_id, development))
    blocked = {development for ids in blocked_by.values() for development in ids}

    median_days = f"{median(closed_times):g}" if closed_times else "-"
    oldest_open = max(((cutoff - task.started).days for task in open_tasks.values()), default=0)
    longest_wait = max(((cutoff - task.waiting_since).days for task in waiting.values()), default=0)

    print(f"period {period_start} <= day < {cutoff}")
    print(f"closed={len(closed_times)} median_cycle_days={median_days}")
    print(f"open={len(open_tasks)} oldest_open_days={oldest_open}")
    print(f"waiting={len(waiting)} max_wait_days={longest_wait} blocked_dev={len(blocked)}")
    print(f"active_links_without_recorded_wait={len(unchecked_blocks)}")
    print("task age_days wait_days blocked_development")
    for task_id, task in sorted(waiting.items(), key=lambda item: (item[1].waiting_since, item[0])):
        age = (cutoff - task.started).days
        wait = (cutoff - task.waiting_since).days
        print(task_id, age, wait, ",".join(sorted(blocked_by[task_id])) or "-")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("cutoff", nargs="+", type=date.fromisoformat)
    args = parser.parse_args()
    try:
        events = read_events(args.directory)
        task_ids = {task for _, task, action in events if action == "start"}
        blocks = list(read_blocks(args.directory, task_ids))
        for cutoff in args.cutoff:
            report(events, blocks, cutoff)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
