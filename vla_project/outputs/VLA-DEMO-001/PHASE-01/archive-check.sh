#!/usr/bin/env bash
set -u
export GIT_OPTIONAL_LOCKS=0
run() {
  printf '\n$'; printf ' %q' "$@"; printf '\n'
  "$@" 2>&1
  printf 'Exit Code: %s\n' "$?"
}
run git -C "$HOME/lerobot_v033" tag --points-at HEAD
run rg -n '^version = ' "$HOME/lerobot_v033/pyproject.toml" "$HOME/lerobot_waveshare/pyproject.toml"
run rg -n '^CODEBASE_VERSION' "$HOME/lerobot_waveshare/lerobot/common/datasets/lerobot_dataset.py"
run ls -l install/roarm_moveit_mtc_demo/lib/roarm_moveit_mtc_demo
run command -v obs
run dpkg-query -W obs-studio
run ls -d '/mnt/c/Program Files/obs-studio' '/mnt/c/Program Files (x86)/obs-studio'
run diff -u /tmp/vla-phase01-git-before /tmp/vla-phase01-git-after
run python3 -B -c '
import pathlib, re
d = pathlib.Path("vla_project/demo")
decisions = (d/"DECISIONS.md").read_text()
assert re.findall(r"^\| (D\d\d) \|", decisions, re.M) == [f"D{i:02d}" for i in range(9)]
for item in ("方案 C 限位工作台", "100 mm", "3 仿真秒", "80%", "每版 5 次", "碰撞结构", "SUPERSEDED"):
    assert item in decisions, item
plans = "\n".join((d/p).read_text() for p in ("DEMO_V1_PLAN.md", "DEMO_V2_PLAN.md"))
assert set(map(int, re.findall(r"DEMO-001\.(\d+)", plans))) == set(range(1,13))
assert all((d/name).stat().st_size > 0 for name in (
    "DESIGN_DISCUSSION.md", "DECISIONS.md", "DEMO_V1_PLAN.md", "DEMO_V2_PLAN.md", "ACCEPTANCE.md",
    "USER_OPERATION.md", "PROGRESS.md", "NEXT_TASK.md", "FILE_STRUCTURE.md", "EXPERIMENTS.md"))
print("D00–D08=9; preserved task identifiers=12; required demo archives=10")
'
