"""Regression checks for the decision queue report CLI."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPORT = Path(__file__).with_name("report.py")


class DecisionQueueTests(unittest.TestCase):
    def run_report(self, events, blocks, *cutoffs):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            (data / "analysis.csv").write_text(
                "task,day,event\n" + events + "\n", encoding="utf-8"
            )
            (data / "blocks.csv").write_text(
                "task,development,start,end\n" + blocks + "\n", encoding="utf-8"
            )
            return subprocess.run(
                [sys.executable, str(REPORT), directory, *cutoffs],
                capture_output=True, text=True,
            )

    def test_second_request_is_rejected_after_first_answer(self):
        result = self.run_report(
            "T,2026-11-02,start\nT,2026-11-03,request\n"
            "T,2026-11-04,answer\nT,2026-11-05,request",
            "T,DEV-X,2026-11-03,",
            "2026-11-06",
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("more than one decision request", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_leftover_block_is_reported_without_open_request(self):
        result = self.run_report(
            "T,2026-11-02,start\nT,2026-11-03,request\nT,2026-11-04,answer",
            "T,DEV-X,2026-11-03,",
            "2026-11-05",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("waiting=0 max_wait_days=0 blocked_dev=0", result.stdout)
        self.assertIn("active_links_without_recorded_wait=1", result.stdout)

    def test_closure_on_cutoff_is_applied_only_on_later_cutoff(self):
        result = self.run_report(
            "T,2026-11-02,start\nT,2026-11-05,close",
            "",
            "2026-11-05", "2026-11-06",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        first, second = result.stdout.split("period ")[1:]
        self.assertIn("closed=0", first)
        self.assertIn("open=1", first)
        self.assertIn("closed=1", second)
        self.assertIn("open=0", second)

    def test_block_release_on_cutoff_is_applied_only_on_later_cutoff(self):
        result = self.run_report(
            "T,2026-11-02,start\nT,2026-11-03,request",
            "T,DEV-X,2026-11-03,2026-11-05",
            "2026-11-05", "2026-11-06",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        first, second = result.stdout.split("period ")[1:]
        self.assertIn("waiting=1 max_wait_days=2 blocked_dev=1", first)
        self.assertIn("waiting=1 max_wait_days=3 blocked_dev=0", second)

    def test_request_and_answer_on_same_day_follow_csv_order(self):
        result = self.run_report(
            "T,2026-11-02,start\nT,2026-11-03,request\nT,2026-11-03,answer",
            "",
            "2026-11-04",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("waiting=0", result.stdout)


if __name__ == "__main__":
    unittest.main()
