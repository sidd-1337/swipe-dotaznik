"""
Markdown report srovnávající dva analytics snapshoty (před/po refaktoru).

Vstupy jsou JSON soubory uložené `save_analytics_snapshot.py`. Výstup je
markdown vhodný do thesis appendix nebo sekce "Empirická validace".

Snapshoty i výstup jsou gitignored (viz `.gitignore`); skript je
commit-nutý jako reprodukční nástroj.

Use:
    python scripts/compare_analytics_snapshots.py --before=baseline --after=refactored
    python scripts/compare_analytics_snapshots.py --before=baseline --after=refactored --out=custom.md
"""
import argparse
import datetime
import json
import os
import sys


_MISSING = "n/a"
_NEW = "nová"


def _load(label, snapshots_dir):
    path = os.path.join(snapshots_dir, f"analytics_{label}.json")
    if not os.path.exists(path):
        raise SystemExit(f"Snapshot not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _delta(before, after, fmt="{:+.3f}"):
    if before is None and after is None:
        return _MISSING
    if before is None:
        return _NEW
    if after is None:
        return "—"
    if isinstance(before, str) or isinstance(after, str):
        return _MISSING if before != after else "—"
    return fmt.format(after - before)


def _fmt(v, fmt="{:.3f}"):
    if v is None:
        return _MISSING
    if isinstance(v, str):
        return v
    return fmt.format(v)


def _row(metric, before, after, *, delta_fmt="{:+.3f}", value_fmt="{:.3f}"):
    return f"| {metric:<22} | {_fmt(before, value_fmt):>9} | {_fmt(after, value_fmt):>9} | {_delta(before, after, delta_fmt):>9} |"


def _tif_peak(analytics):
    irt = analytics.get("irt_analysis") or {}
    tif = irt.get("test_information") or []
    theta = irt.get("theta_range") or []
    if not tif or not theta:
        return None, None
    idx = max(range(len(tif)), key=lambda i: tif[i])
    return tif[idx], theta[idx]


def _safe_get(d, *keys):
    for k in keys:
        if d is None:
            return None
        d = d.get(k)
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--before", required=True, help="Snapshot label produced before the change (e.g. 'baseline').")
    parser.add_argument("--after", required=True, help="Snapshot label produced after the change (e.g. 'refactored').")
    parser.add_argument("--snapshots-dir", default=None, help="Directory with snapshot JSONs (default: backend/tests/snapshots).")
    parser.add_argument("--out", default=None, help="Output markdown path (default: snapshots-dir/compare_<before>_vs_<after>.md).")
    args = parser.parse_args()

    backend_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    snapshots_dir = args.snapshots_dir or os.path.join(backend_root, "tests", "snapshots")
    out_path = args.out or os.path.join(snapshots_dir, f"compare_{args.before}_vs_{args.after}.md")

    snap_b = _load(args.before, snapshots_dir)
    snap_a = _load(args.after, snapshots_dir)

    meta_b, meta_a = snap_b["metadata"], snap_a["metadata"]
    a_b, a_a = snap_b["analytics"], snap_a["analytics"]

    # --- Aggregate metrics ---
    desc_b, desc_a = a_b.get("descriptive") or {}, a_a.get("descriptive") or {}
    rel_b, rel_a = a_b.get("reliability") or {}, a_a.get("reliability") or {}
    completion_b = a_b.get("completion_stats") or {}
    completion_a = a_a.get("completion_stats") or {}

    tif_max_b, tif_theta_b = _tif_peak(a_b)
    tif_max_a, tif_theta_a = _tif_peak(a_a)

    # Optional new metrics that may appear only in `after`:
    pearson_b = _safe_get(a_b, "engagement_correlation", "pearson_r")
    pearson_a = _safe_get(a_a, "engagement_correlation", "pearson_r")

    swipe_b = a_b.get("swipe_behavior") or {}
    swipe_a = a_a.get("swipe_behavior") or {}
    dk_count_b = _safe_get(swipe_b, "by_response", "dk", "count")
    dk_count_a = _safe_get(swipe_a, "by_response", "dk", "count")

    # --- Markdown ---
    lines = []
    lines.append(f"# Srovnání analytiky: {args.before} vs {args.after}\n")
    lines.append(
        f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}  "
        f"/ git: {meta_b.get('git_commit', '?')}..{meta_a.get('git_commit', '?')}"
    )
    lines.append(
        f"Dataset: {meta_a.get('questionnaire_title', '?')}, "
        f"n_completed={meta_a.get('n_completed', '?')} "
        f"(simulated={meta_a.get('n_simulated', '?')}, real={meta_a.get('n_real', '?')})\n"
    )

    lines.append("## Souhrnné metriky\n")
    lines.append("| Metrika                |    before |     after |         Δ |")
    lines.append("|------------------------|-----------|-----------|-----------|")
    lines.append(_row("n respondents (eval)", desc_b.get("n"), desc_a.get("n"), delta_fmt="{:+d}", value_fmt="{:d}"))
    lines.append(_row("Cronbachovo α", rel_b.get("alpha"), rel_a.get("alpha")))
    lines.append(_row("SEM", rel_b.get("sem"), rel_a.get("sem")))
    lines.append(_row("Mean theta", _safe_get(desc_b, "theta", "mean"), _safe_get(desc_a, "theta", "mean")))
    lines.append(_row("SD theta", _safe_get(desc_b, "theta", "std"), _safe_get(desc_a, "theta", "std")))
    lines.append(_row("Mean score (raw)", _safe_get(desc_b, "score", "mean"), _safe_get(desc_a, "score", "mean")))
    lines.append(_row("Mean engagement", _safe_get(desc_b, "engagement_score", "mean"), _safe_get(desc_a, "engagement_score", "mean")))
    lines.append(_row("SD score (raw)", _safe_get(desc_b, "score", "std"), _safe_get(desc_a, "score", "std")))
    lines.append(_row("TIF max", tif_max_b, tif_max_a, delta_fmt="{:+.3f}"))
    lines.append(_row("TIF max @ θ", tif_theta_b, tif_theta_a, delta_fmt="{:+.2f}", value_fmt="{:.2f}"))
    lines.append(_row("Pearson r(eng×base)", pearson_b, pearson_a))
    lines.append(_row("DK count (swipe behav.)", dk_count_b, dk_count_a, delta_fmt="{:+d}", value_fmt="{:d}"))
    lines.append("")

    # --- Per-item table ---
    items_b = {it["question_id"]: it for it in (a_b.get("item_analysis") or [])}
    items_a = {it["question_id"]: it for it in (a_a.get("item_analysis") or [])}
    common_qids = sorted(set(items_b) & set(items_a), key=lambda qid: items_a[qid].get("order", 0))

    if common_qids:
        lines.append("## Po-položkové metriky (jen položky s rozdílem)\n")
        lines.append("| #   | mean_certainty Δ | difficulty Δ | r(pb) Δ |")
        lines.append("|-----|------------------|--------------|---------|")

        for qid in common_qids:
            ib, ia = items_b[qid], items_a[qid]
            d_cert = (ia.get("mean_certainty") or 0.0) - (ib.get("mean_certainty") or 0.0)
            d_diff = (ia.get("difficulty_empirical") or 0.0) - (ib.get("difficulty_empirical") or 0.0)
            d_pb = (ia.get("point_biserial") or 0.0) - (ib.get("point_biserial") or 0.0)
            if abs(d_cert) < 1e-4 and abs(d_diff) < 1e-4 and abs(d_pb) < 1e-4:
                continue
            order = ia.get("order", "?")
            lines.append(f"| Q{order:<2} | {d_cert:+.4f}        | {d_diff:+.4f}    | {d_pb:+.4f} |")
        lines.append("")

    # --- Notes ---
    lines.append("## Poznámky\n")
    lines.append(f"- before: label `{meta_b.get('label')}`, commit `{meta_b.get('git_commit')}`, ")
    lines.append(f"  n_simulated={meta_b.get('n_simulated')}, n_real={meta_b.get('n_real')}.")
    lines.append(f"- after: label `{meta_a.get('label')}`, commit `{meta_a.get('git_commit')}`, ")
    lines.append(f"  n_simulated={meta_a.get('n_simulated')}, n_real={meta_a.get('n_real')}.")
    lines.append(f"- `n/a` = klíč chybí v daném snapshotu (typicky nová metrika v *after*).")
    lines.append(f"- `nová` = metrika existuje pouze v *after*.")

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Comparison saved: {out_path}")
    print(f"  before={args.before} ({meta_b.get('git_commit')}) vs after={args.after} ({meta_a.get('git_commit')})")


if __name__ == "__main__":
    main()
