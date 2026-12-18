"""验证已冻结记录；仅处理磁盘上的结果。"""
import json
from pathlib import Path
import re

base = Path.cwd().parent
def jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]

published = json.loads((base/"OFFICIAL-014/matrix-results.json").read_text())
assert published["completed"]
selected=[]
for final in published["cases"]:
    run=final["run"]
    repeat=jsonl(Path("verification")/f"grasp-{run}.jsonl")
    fresh=next(row for row in repeat if row.get("case")==final["case"])
    assert {k:v for k,v in final.items() if k!="run"}==fresh
    task=base/"OFFICIAL-014"/run/final["task"]
    needed=["raw.png","annotated.png","vision-prepare.cdr","vision-before-action.cdr","detections.json",
            "plan-start.cdr","selected.cdr","execution-end.cdr","runtime-fk.json","action.log",
            f"candidate_{final['selected']}-truth.txt",f"candidate_{final['selected']}-recheck.txt"]
    assert all((task/filename).is_file() for filename in needed)
    line = next(item for item in (base/"OFFICIAL-014"/run/"development.log").read_text().splitlines()
                if item.startswith(f"PASS {final['case']} "))
    assert json.loads(line.split(" ",2)[2])["task"]==final["task"]
    assert final["vision_error_mm"] <= (5 if final["case"] in ("F07","F08") else 3)
    assert final["net_mm"]>=2 and final["truth_net_mm"]>=2
    assert final["collision_max_ms"]<=2 and final["fcl_max_ms"]<=10
    assert abs(final["lift_mm"]-30)<=1 and abs(final["retreat_mm"]-30)<=1
    assert (final["mtc"],final["moveit"],final["arm"],final["gripper"],final["home_ok"])==(4,1,8,3,True)
    selected.append(final)

assert len(selected)==10
assert len({r["run"] for r in selected})==3
old=base/"OFFICIAL-011"/"run-8f6gkz"
marks=re.findall(r"^PASS ([PNS]\d+)",(old/"development.log").read_text(),re.M)
assert [len({m for m in marks if m.startswith(k)}) for k in "PNS"]==[16,20,6]
old_rows=[r for r in jsonl(Path("verification/official011-audit.jsonl")) if "case" in r]
assert len(old_rows)==8
visual=jsonl(base/"OFFICIAL-012"/"run-BIFYRb"/"matrix.jsonl")
location=jsonl(base/"OFFICIAL-013"/"run-AX2ORh"/"matrix.jsonl")
assert {r["case"] for r in visual if r["ok"]}=={f"V{i:02d}" for i in range(1,15)}
assert {r["case"] for r in location if r["pass_"]}=={f"L{i:02d}" for i in range(1,16)}
assert {f"S{i:02d}" for i in range(1,19)}<=published["safety"].keys()
assert published["other"]=={"safety_passes":18,"stop_joint_delta_rad":0.0}
Path("verification/reviewed-grasps.json").write_text(json.dumps(selected,indent=2,ensure_ascii=False)+"\n")
print("OFFICIAL-011 P=16 N=20 S=6 Mock=8; OFFICIAL-012 V=14; OFFICIAL-013 L=15; OFFICIAL-014 S=18 F=10 across 3 runs")
