"""Audit all raw Exp 1 logs and save a verified JSON summary."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOG_ROOT = ROOT / "Report" / "evidence" / "driving"
OUT_PATH = ROOT / "artifacts" / "experiments" / "exp1_verified.json"


def audit_dir(base: Path) -> list[dict]:
    out = []
    if not base.exists():
        return out
    for sf in sorted(base.rglob("summary.json")):
        folder = sf.parent
        s = json.loads(sf.read_text(encoding="utf-8-sig"))
        rows = [json.loads(l) for l in (folder / "decisions.jsonl").open(encoding="utf-8-sig") if l.strip()]
        d = [r for r in rows if r.get("type") == "decision"]
        a = next((r for r in d if r.get("lap") == 0), None)
        b = next((r for r in d if r.get("lap") == 3), None)
        cl = round((b["frame_end"] - a["frame_end"]) / 59.7275, 2) if (a and b) else None
        valid_laps = [r.get("lap") for r in d if isinstance(r.get("lap"), int) and r.get("lap") < 100]
        max_lap = max(valid_laps) if valid_laps else None
        t4 = sum(r.get("terrainType") == 4 for r in d)
        ov = sum(bool(r.get("steer_override")) for r in d)
        src = dict(Counter(r.get("source") for r in d))
        tr = dict(Counter(r.get("state_transition") for r in d if r.get("state_transition")))
        rec = {
            "run": str(folder.relative_to(base)),
            "finished": bool(s.get("finished")),
            "reason": s.get("reason"),
            "wall_s": round(float(s.get("seconds", 0.0)), 2),
            "crossline_s": cl,
            "decisions": len(d),
            "max_lap": max_lap,
            "last_cp": d[-1].get("cp") if d else None,
            "last_place_zero_based": (b.get("place") if b else (d[-1].get("place") if d else None)),
            "terrain4": t4,
            "terrain4_pct": round(100.0 * t4 / len(d), 1) if d else 0.0,
            "steer_overrides": ov,
            "sources": src,
            "transitions": tr,
            "pd_use_terrain": s.get("pd_use_terrain"),
            "state_file": s.get("state_file"),
        }
        out.append(rec)
    return out


def main() -> None:
    res = {
        "exp1_gp": audit_dir(LOG_ROOT / "exp1"),
        "exp1_tt": audit_dir(LOG_ROOT / "exp1_tt"),
    }
    if len(res["exp1_gp"]) != 6:
        raise ValueError("Expected all six GP trials in Report/evidence/driving/exp1")
    OUT_PATH.parent.mkdir(exist_ok=True, parents=True)
    OUT_PATH.write_text(json.dumps(res, indent=2), encoding="utf-8")
    for k, items in res.items():
        print(f"=== {k} ({len(items)} runs) ===")
        for r in items:
            print(
                f"  {r['run']:30s} | fin={str(r['finished']):5s} | wall={r['wall_s']:6.2f}s | "
                f"cl={str(r['crossline_s']):>6s}s | dec={r['decisions']:4d} | max_lap={r['max_lap']} | "
                f"t4={r['terrain4']:4d} ({r['terrain4_pct']:4.1f}%) | ov={r['steer_overrides']:3d} | "
                f"src={r['sources']} | tr={r['transitions']}"
            )


if __name__ == "__main__":
    main()
