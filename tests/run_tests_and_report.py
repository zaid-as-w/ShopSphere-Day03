"""
Executes the ShopSphere acceptance test suite and writes real test reports:
  - reports/testing_report.txt
  - reports/test_results.csv
"""

from __future__ import annotations

import csv
import io
import sys
import time
import unittest
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

REPORTS_DIR = PROJECT_ROOT / "reports"


class RecordingTestResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records: list[dict[str, str]] = []
        self._start_time = 0.0

    def startTest(self, test):
        self._start_time = time.perf_counter()
        super().startTest(test)

    def _record(self, test, status: str, detail: str = ""):
        elapsed_ms = round((time.perf_counter() - self._start_time) * 1000, 2)
        self.records.append(
            {
                "test_name": test.id().split(".")[-1],
                "description": (test.shortDescription() or "").strip(),
                "status": status,
                "duration_ms": str(elapsed_ms),
                "detail": detail.replace("\n", " ").strip()[:300],
            }
        )

    def addSuccess(self, test):
        super().addSuccess(test)
        self._record(test, "PASS", "Assertion passed")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "FAIL", str(err[1]))

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "ERROR", str(err[1]))


def run_tests_and_export() -> bool:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    loader = unittest.TestLoader()
    suite = loader.discover(str(PROJECT_ROOT / "tests"), pattern="test_*.py")
    buf = io.StringIO()
    runner = unittest.TextTestRunner(stream=buf, verbosity=2, resultclass=RecordingTestResult)
    result: RecordingTestResult = runner.run(suite)  # type: ignore[assignment]

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    csv_path = REPORTS_DIR / "test_results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["test_name", "description", "status", "duration_ms", "detail"])
        writer.writeheader()
        writer.writerows(result.records)

    txt_lines = [
        "=" * 78,
        "SHOPSPHERE - ACCEPTANCE TESTING REPORT",
        "=" * 78,
        f"Executed At : {timestamp}",
        f"Total Tests : {result.testsRun}",
        f"Passed      : {result.testsRun - len(result.failures) - len(result.errors)}",
        f"Failed      : {len(result.failures)}",
        f"Errors      : {len(result.errors)}",
        f"Overall     : {'PASSED' if result.wasSuccessful() else 'FAILED'}",
        "",
        "DETAILED RESULTS",
        "-" * 78,
    ]
    for rec in result.records:
        txt_lines.append(f"[{rec['status']}] {rec['test_name']} ({rec['duration_ms']} ms)")
        txt_lines.append(f"       {rec['description']}")
    txt_lines.append("-" * 78)
    txt_lines.append("RAW UNITTEST OUTPUT:")
    txt_lines.append(buf.getvalue())
    txt_lines.append("=" * 78)

    txt_path = REPORTS_DIR / "testing_report.txt"
    txt_path.write_text("\n".join(txt_lines), encoding="utf-8")
    print(f"[OK] Saved testing report TXT: {txt_path}")
    print(f"[OK] Saved testing report CSV: {csv_path}")
    print(f"     Summary: {result.testsRun} run, {len(result.failures)} failed, {len(result.errors)} errors")
    return result.wasSuccessful()


if __name__ == "__main__":
    ok = run_tests_and_export()
    sys.exit(0 if ok else 1)
