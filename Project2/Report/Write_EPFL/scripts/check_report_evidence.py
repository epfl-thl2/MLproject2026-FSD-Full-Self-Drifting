"""Check reported statistics against stored records, without a GPU or an emulator."""
from collections import Counter
import json
from pathlib import Path
from statistics import mean, stdev

REPORT = Path(__file__).resolve().parents[2]
EVIDENCE = REPORT / "evidence"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(condition, description):
    if not condition:
        raise ValueError(description)
    print("OK", description)


def main():
    tex = (REPORT / "Write_IEEE/main.tex").read_text(encoding="utf-8")
    offline = read(REPORT / "Write_EPFL/experiments/offline_results.json")
    variants = offline["part3_state_head_ablations"]["variants"]
    table = tex.split("Deployed 2-step Weighted MLP", 1)[1].split(r"\end{tabular}", 1)[0]
    lines = [s for s in table.splitlines() if s.count("&") == 6 and r"\pm" in s]
    ordered = ["full_weighted_2step_mlp", "ablate_single_frame_mlp",
               "ablate_linear_probe_2step", "ablate_unweighted_2step_mlp"]
    check(len(lines) == len(ordered) == len(variants), "Table II ablation rows")
    for name, line in zip(ordered, lines):
        runs = variants[name]["seeds"]
        check(sorted(r["seed"] for r in runs) == list(range(2026, 2031)), name + " seeds")
        for prefix, cells in (("full", line.split("&")[1:4]), ("clean", line.split("&")[4:7])):
            for metric, cell in zip(("auroc", "ap", "f1"), cells):
                key = f"test_{prefix}_{metric}"
                values = [r[key] for r in runs]
                expected = f"{mean(values):.3f}" + r"\pm" + f"{stdev(values):.3f}"
                check(expected in cell.replace(" ", ""), f"{name} {key} {expected}")

    rows = [json.loads(line) for line in
            (EVIDENCE / "ppo_20261128_173605.jsonl").read_text(encoding="utf-8").splitlines()]
    counts = Counter(r["type"] for r in rows)
    check(counts == {"step": 5407, "episode": 196, "update": 42}, str(counts))
    reasons = Counter(r["reason"] for r in rows if r["type"] == "episode")
    check(sorted(reasons.values()) == [4, 4, 76, 112], str(reasons))
    tail = [r for r in rows if r["type"] == "step"][-500:]
    free = [r for r in tail if not r["prestart"] and not r["forced_action"]]
    check(len(free) == 453 and sum(r["action"] == "accelerate" for r in free) == 426,
          "PPO 426/453 straight accelerations in the last 500 steps")

    predictions = read(EVIDENCE / "frame_prediction.json")
    for run, record in predictions.items():
        test = record["test"]
        print(run, test["samples"], "pairs, model/copy MAE",
              round(test["model_mae_255"], 2), round(test["copy_mae_255"], 2))
    future = read(EVIDENCE / "lookahead.json")
    for key, events in future["events"].items():
        scored = sum(e["scored"] for e in events.values())
        total = sum(e["events"] for e in events.values())
        hits = sum(e["hits"] for e in events.values())
        check((future["k"], scored, total) == (63, 103, 157), f"{key}: {hits}/{scored} hits")


if __name__ == "__main__":
    main()
