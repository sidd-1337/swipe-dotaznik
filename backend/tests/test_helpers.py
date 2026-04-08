"""
Shared test infrastructure — logging, assertions, and report generation.

All test files import from here to ensure consistent output format
and automatic logging to test_*_results.txt files.
"""

import os
import sys

os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8")

# Ensure backend is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestRunner:
    """Test runner with logging and report generation."""

    def __init__(self, name: str):
        self.name = name
        self.PASS = 0
        self.FAIL = 0
        self.LOG = []

    def log_ok(self, msg):
        self.PASS += 1
        print(f"  [PASS] {msg}")
        self.LOG.append(f"  [PASS] {msg}")

    def log_fail(self, msg):
        self.FAIL += 1
        print(f"  [FAIL] {msg}")
        self.LOG.append(f"  [FAIL] {msg}")

    def check(self, condition, pass_msg, fail_msg):
        if condition:
            self.log_ok(pass_msg)
        else:
            self.log_fail(fail_msg)

    def section(self, title):
        line = "=" * 70
        print(f"\n{line}")
        print(title)
        print(line)
        self.LOG.append(f"\n{line}")
        self.LOG.append(title)
        self.LOG.append(line)

    def subsection(self, title):
        line = "-" * 60
        print(f"\n{line}")
        print(f"  {title}")
        print(line)
        self.LOG.append(f"\n{line}")
        self.LOG.append(f"  {title}")
        self.LOG.append(line)

    def detail(self, msg):
        print(f"    {msg}")
        self.LOG.append(f"    {msg}")

    def summary(self):
        self.section("TEST SUMMARY")
        total = self.PASS + self.FAIL
        summary = f"Results: {self.PASS}/{total} passed, {self.FAIL} failed"
        print(summary)
        self.LOG.append(summary)

        if self.FAIL == 0:
            verdict = "ALL TESTS PASSED"
        else:
            verdict = f"{self.FAIL} TESTS FAILED"
        print(verdict)
        self.LOG.append(verdict)

        # Save report
        log_dir = os.path.join(os.path.dirname(__file__), "..", "..")
        log_path = os.path.join(log_dir, f"test_{self.name}_results.txt")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"{self.name.upper()} — Test Report\n")
            f.write(f"Date: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total: {self.PASS}/{total} passed, {self.FAIL} failed\n")
            f.write("\n".join(self.LOG))
        print(f"\nTest log saved to: {os.path.abspath(log_path)}")

        return self.FAIL
