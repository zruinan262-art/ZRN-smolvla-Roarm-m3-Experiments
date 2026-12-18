"""Summarize immutable case rows without interpreting skipped cases as passes."""
import json
import math
from pathlib import Path
import re
import statistics

root = Path(__file__).resolve().parent

def metrics(values):
    x = sorted(values)
    index = (len(x)-1)*.95
    lower = math.floor(index)
    p95 = x[lower] + (x[math.ceil(index)]-x[lower])*(index-lower)
    return {"mean": statistics.mean(x), "rmse": math.sqrt(statistics.mean(a*a for a in x)),
            "p95": p95, "max": max(x)}

def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.startswith("{")]

def read_run(run):
    audit = run/"audit.jsonl"
    log = run/"development.log"
    records = [row for row in rows(audit) if "case" in row] if audit.is_file() else []
    lines = log.read_text().splitlines() if log.is_file() else []
    return {
        "run": run.name, "cases": records,
        "attempts": [line.split()[1] for line in lines if line.startswith("ATTEMPT ")],
        "safety": [line.split()[1] for line in lines if re.match(r"PASS S\d\d ", line)],
        "reset_safety": [line for line in lines if line.startswith("PASS RESET_SAFE ")],
        "exceptions": [line for line in lines if re.match(r"\w*(?:Error|Exception):",line)],
        "exit_codes": (run/"exit-codes.log").read_text().splitlines() if (run/"exit-codes.log").is_file() else [],
    }

if __name__ == "__main__":
    base = json.loads((root.parent/"OFFICIAL-014/matrix-results.json").read_text())["cases"]
    runs = [read_run(run) for run in sorted(root.glob("run-*/"))]
    stress_rows = {row["case"]:row for run in runs for row in run["cases"] if row["case"].startswith("T")}
    attempted = {case for run in runs for case in run["attempts"]}
    stress = {
        item["case"]: (stress_rows.get(item["case"]) or
                       {"status":"ATTEMPT_FAILED_OR_UNAUDITED" if item["case"] in attempted else "NOT_RUN"})
        for item in json.loads((root/"stress-cases.json").read_text())["cases"]
    }
    print(json.dumps({"baseline_vision_mm": metrics([r["vision_error_mm"] for r in base]),
                      "baseline_scene_placement_mm": metrics([r["xy_error_mm"] for r in base]),
                      "runs": runs, "stress": stress}, ensure_ascii=False, indent=2))
