"""
Generate the golden TIF/ICC fixture from the pinned burnout questionnaire.

Run: cd backend && python scripts/generate_tif_icc_fixture.py
Output: backend/tests/fixtures/golden_tif_icc.json

Regenerate only when the burnout questionnaire IRT parameters change
deliberately (then update tests/fixtures/burnout_questions.py too).
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.analytics_service import _irt_analysis
from tests.fixtures.burnout_questions import BURNOUT_QUESTIONS


def main():
    result = _irt_analysis(BURNOUT_QUESTIONS)
    fixture = {
        "source": "burnout_questions.py (transcribed from seed_demo.py 2026-04-30)",
        "n_items": len(BURNOUT_QUESTIONS),
        "theta_range": [round(t, 6) for t in result["theta_range"]],
        "test_information": [round(v, 6) for v in result["test_information"]],
        "standard_error": [round(v, 6) for v in result["standard_error"]],
        "icc": [
            {
                "question_id": curve["question_id"],
                "order": curve["order"],
                "a": curve["a"],
                "b": curve["b"],
                "c": curve["c"],
                "probabilities": [round(p, 6) for p in curve["probabilities"]],
            }
            for curve in result["icc_curves"]
        ],
    }

    out_path = os.path.join(
        os.path.dirname(__file__), "..", "tests", "fixtures", "golden_tif_icc.json"
    )
    out_path = os.path.normpath(out_path)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(fixture, f, indent=2, ensure_ascii=False)
    print(f"Wrote {out_path}")
    print(f"  n_items={fixture['n_items']}, theta_range=[{fixture['theta_range'][0]}..{fixture['theta_range'][-1]}], n_points={len(fixture['theta_range'])}")
    print(f"  TIF max={max(fixture['test_information']):.4f} at theta={fixture['theta_range'][fixture['test_information'].index(max(fixture['test_information']))]:.2f}")


if __name__ == "__main__":
    main()
