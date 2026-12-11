"""Checks on the checks. Run: python verify_band.py

1. The model as designed passes every check.
2. Deliberately broken models fail the check that should catch them.
3. A resized pod rebuilds, its sizes follow the parameters and it still passes.
No model file is exported; only out/verify_report.json is written.
"""
import json
import sys
from pathlib import Path

import build_band


def failed_checks(report):
    return [item["name"] for item in report["checks"] if not item["ok"]]


def run(overrides):
    params = dict(build_band.PARAMS)
    params.update(overrides)
    return build_band.build(params, export=False)[-1]


def main():
    results = []

    def record(name, ok, detail):
        results.append({"name": name, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name + " - " + detail)

    baseline = run({})
    record("as designed: every check passes", baseline["pass"], f"{len(baseline['checks'])} checks, failed: {failed_checks(baseline) or 'none'}")

    broken = [
        ("haptic actuator pushed into the cell", {"lra_x": 8.0}, "no interference between any two solids"),
        ("cell 1 mm thicker", {"cell_t": 5.45}, "height stack fits the pod"),
        ("cell 3 mm longer", {"cell_l": 23.0}, "all listed clearances meet their minimum"),
        ("photodiodes 1.5 mm further out", {"pd_offset_x": 5.7}, "window overlaps the floor past every opening >= 0.8"),
        ("shoulder 0.7 mm deep", {"shoulder_depth": 0.7}, "thinnest wall between cavity and outside >= 0.6"),
        ("wall 0.9 mm", {"wall": 0.9}, "thinnest wall between cavity and outside >= 0.6"),
        ("cradle flange barely on the shoulder", {"shoulder_depth": 0.25}, "cradle flange overlaps the pod shoulder >= 0.2 all round"),
        ("shell joint with a 0.02 mm fit", {"joint_fit": 0.02}, "Form 3+: fits between printed parts >= 0.10 per side"),
        ("top shell 0.15 mm over the status LEDs", {"top_skin": 0.15}, "Form 3+: every wall >= 0.3 (Formlabs minimum 0.2)"),
        ("spring finger 1.5 mm thick", {"finger_t": 1.5}, "Form 3+: spring finger strain <= half of Grey V4 elongation at break"),
        ("printed in Rigid 10K", {"resin": "Rigid 10K", "resin_elongation_pct": 1.0, "resin_modulus_mpa": 10000.0}, "Form 3+: spring finger strain <= half of Rigid 10K elongation at break"),
    ]
    for label, overrides, expected in broken:
        report = run(overrides)
        failed = failed_checks(report)
        record(f"broken on purpose: {label}", expected in failed, f"failed: {failed or 'nothing'}")

    resized_overrides = {
        "pod_l": 36.0, "pod_w": 24.0, "pod_h": 9.4, "cell_t": 4.95,
        "target_l": 36.0, "target_w": 24.0, "target_h": 9.4,
    }
    resized = run(resized_overrides)
    info = resized["info"]
    sizes_follow = info["pod_mm"] == [36.0, 24.0, 9.4] and info["cradle_mm"][0] == round(baseline["info"]["cradle_mm"][0] + 2.0, 2)
    capacity_follows = info["cell_mah"] > baseline["info"]["cell_mah"]
    record(
        "resized pod 36 x 24 x 9.4 with a 4.95 mm cell: rebuilds, sizes follow, checks pass",
        resized["pass"] and sizes_follow and capacity_follows,
        f"pod {info['pod_mm']}, cradle {info['cradle_mm']}, cell {info['cell_mah']} mAh, failed: {failed_checks(resized) or 'none'}",
    )

    again = run({})
    same = json.dumps(again, sort_keys=True) == json.dumps(baseline, sort_keys=True)
    record("as designed again: identical report", same, "PARAMS untouched by the experiments")

    out_dir = Path(__file__).parent / "out"
    out_dir.mkdir(exist_ok=True)
    summary = {"pass": all(item["ok"] for item in results), "results": results}
    (out_dir / "verify_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    sys.exit(0 if summary["pass"] else 1)


if __name__ == "__main__":
    main()
