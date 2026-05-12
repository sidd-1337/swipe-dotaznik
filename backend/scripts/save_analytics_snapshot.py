"""
Uloží aktuální výstup compute_analytics() pro daný dotazník do JSON
souboru s metadaty (git commit, timestamp, dataset). Slouží jako
auditní stopa pro pozdější srovnání (compare_analytics_snapshots.py)
a empirickou validaci v textu thesis.

Snapshot je gitignored — viz .gitignore patterns
`backend/tests/snapshots/analytics_*.json`. Skript je commit-nutý jako
reprodukční nástroj.

Use:
    python scripts/save_analytics_snapshot.py --label=baseline
    python scripts/save_analytics_snapshot.py --label=baseline --questionnaire-title=Burnout
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

# Force UTF-8 stdout so Unicode characters print on Windows.
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.database import SessionLocal
from app.models.questionnaire import Questionnaire
from app.models.respondent_session import RespondentSession
from app.services.analytics_service import compute_analytics


_DECIMALS = 6


def _round_floats(obj):
    """Recursively round floats to _DECIMALS for stable JSON diffs."""
    if isinstance(obj, float):
        return round(obj, _DECIMALS)
    if isinstance(obj, dict):
        return {k: _round_floats(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_round_floats(x) for x in obj]
    return obj


def _git_short_sha():
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            stderr=subprocess.DEVNULL,
        )
        return out.decode("utf-8").strip()
    except Exception:
        return "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--label", required=True, help="Snapshot label, e.g. 'baseline'.")
    parser.add_argument("--questionnaire-title", default="Burnout", help="Title prefix to find the questionnaire.")
    parser.add_argument("--out", default=None, help="Output path (default: tests/snapshots/analytics_<label>.json)")
    args = parser.parse_args()

    backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if args.out is None:
        out_dir = os.path.join(backend_root, "tests", "snapshots")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"analytics_{args.label}.json")
    else:
        out_path = os.path.abspath(args.out)

    db = SessionLocal()
    try:
        # Find questionnaire by title substring (case-insensitive).
        needle = args.questionnaire_title.lower()
        questionnaires = db.query(Questionnaire).all()
        match = next((q for q in questionnaires if needle in q.title.lower()), None)
        if match is None:
            raise SystemExit(f"No questionnaire title contains: {args.questionnaire_title!r}")

        # Count datasets for metadata.
        n_simulated = (
            db.query(RespondentSession)
            .filter(
                RespondentSession.questionnaire_id == match.id,
                RespondentSession.is_simulated.is_(True),
            )
            .count()
        )
        n_real = (
            db.query(RespondentSession)
            .filter(
                RespondentSession.questionnaire_id == match.id,
                RespondentSession.is_simulated.is_(False),
            )
            .count()
        )
        n_completed = (
            db.query(RespondentSession)
            .filter(
                RespondentSession.questionnaire_id == match.id,
                RespondentSession.is_completed.is_(True),
            )
            .count()
        )

        analytics = compute_analytics(db, match.id)
    finally:
        db.close()

    snapshot = {
        "metadata": {
            "label": args.label,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "git_commit": _git_short_sha(),
            "questionnaire_title": match.title,
            "questionnaire_id": match.id,
            "n_completed": n_completed,
            "n_simulated": n_simulated,
            "n_real": n_real,
            "code_version_marker": args.label,
        },
        "analytics": _round_floats(analytics),
    }

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)

    print(f"Snapshot saved: {out_path}")
    print(f"  label={args.label}, git={snapshot['metadata']['git_commit']}, n_completed={n_completed}")

    # Sanity summary
    desc = analytics.get("descriptive") or {}
    rel = analytics.get("reliability") or {}
    irt = analytics.get("irt_analysis") or {}
    if desc:
        print(
            f"  n={desc.get('n')}, "
            f"theta_mean={desc.get('theta', {}).get('mean'):.4f}, "
            f"score_mean={desc.get('score', {}).get('mean'):.4f}"
        )
    if rel:
        print(f"  Cronbach alpha={rel.get('alpha')}, SEM={rel.get('sem')}")
    if irt and irt.get("test_information"):
        tif = irt["test_information"]
        peak_idx = max(range(len(tif)), key=lambda i: tif[i])
        print(f"  TIF max={tif[peak_idx]:.4f} @ theta={irt['theta_range'][peak_idx]:.2f}")


if __name__ == "__main__":
    main()
