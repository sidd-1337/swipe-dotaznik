"""
Run all analytics test suites and produce a combined report.

Usage: cd backend && python tests/run_all_tests.py
"""

import os
import sys
import subprocess
import datetime

os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8")

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(TESTS_DIR)

test_files = [
    ("IRT 3PL & Fisher Information", "test_irt_functions.py"),
    ("Fuzzy Certainty (Mamdani)", "test_fuzzy_certainty.py"),
    ("Score Computation", "test_score_computation.py"),
    ("Reliability (Cronbach α, r_pb)", "test_reliability.py"),
    ("TIF, SE & ICC Curves", "test_tif_icc.py"),
    ("TIF/ICC Golden Snapshot", "test_tif_icc_snapshot.py"),
    ("Descriptive Stats & Aggregations", "test_statistics.py"),
    ("Input Method Storage", "test_input_method_storage.py"),
    ("Session Evaluability", "test_evaluability.py"),
    ("Analytics API Integration", "test_analytics_api.py"),
]

print("=" * 70)
print("RUNNING ALL ANALYTICS TEST SUITES")
print(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 70)

all_output = []
total_pass = 0
total_fail = 0
results = []

for name, filename in test_files:
    print(f"\n{'─' * 70}")
    print(f"▶ {name} ({filename})")
    print(f"{'─' * 70}")

    result = subprocess.run(
        [sys.executable, os.path.join(TESTS_DIR, filename)],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    output = result.stdout
    print(output)
    if result.stderr:
        print(result.stderr)

    all_output.append(f"\n{'='*70}")
    all_output.append(f"Suite: {name} ({filename})")
    all_output.append(f"{'='*70}")
    all_output.append(output)

    # Count passes/fails
    passes = output.count("[PASS]")
    fails = output.count("[FAIL]")
    total_pass += passes
    total_fail += fails
    status = "PASS" if fails == 0 else "FAIL"
    results.append((name, passes, fails, status))

# Combined summary
print("\n" + "=" * 70)
print("COMBINED TEST RESULTS")
print("=" * 70)
print(f"\n  {'Suite':45s}  {'Pass':>5}  {'Fail':>5}  {'Status':>7}")
print(f"  {'—'*45}  {'—'*5}  {'—'*5}  {'—'*7}")
for name, p, f, s in results:
    print(f"  {name:45s}  {p:5d}  {f:5d}  {s:>7}")
print(f"  {'—'*45}  {'—'*5}  {'—'*5}  {'—'*7}")
print(f"  {'TOTAL':45s}  {total_pass:5d}  {total_fail:5d}  {'PASS' if total_fail == 0 else 'FAIL':>7}")

total = total_pass + total_fail
verdict = f"\nResults: {total_pass}/{total} passed, {total_fail} failed"
print(verdict)
if total_fail == 0:
    print("ALL TESTS PASSED")
else:
    print(f"{total_fail} TESTS FAILED")

# Save combined report
report_path = os.path.join(BACKEND_DIR, "..", "test_analytics_combined_results.txt")
with open(report_path, "w", encoding="utf-8") as f:
    f.write("Analytics Service — Combined Test Report\n")
    f.write(f"Date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"Total: {total_pass}/{total} passed, {total_fail} failed\n\n")

    f.write(f"{'Suite':45s}  {'Pass':>5}  {'Fail':>5}  {'Status':>7}\n")
    f.write(f"{'—'*45}  {'—'*5}  {'—'*5}  {'—'*7}\n")
    for name, p, fl, s in results:
        f.write(f"{name:45s}  {p:5d}  {fl:5d}  {s:>7}\n")
    f.write(f"{'—'*45}  {'—'*5}  {'—'*5}  {'—'*7}\n")
    f.write(f"{'TOTAL':45s}  {total_pass:5d}  {total_fail:5d}  {'PASS' if total_fail == 0 else 'FAIL':>7}\n")

    f.write("\n" + "=" * 70 + "\n")
    f.write("DETAILED OUTPUT\n")
    f.write("=" * 70 + "\n")
    f.write("\n".join(all_output))

print(f"\nCombined report saved to: {os.path.abspath(report_path)}")
