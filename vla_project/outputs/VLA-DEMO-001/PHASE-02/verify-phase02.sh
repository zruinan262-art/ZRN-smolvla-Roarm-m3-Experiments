#!/usr/bin/env bash
set -u
export GIT_OPTIONAL_LOCKS=0 LC_ALL=C
e=vla_project/outputs/VLA-DEMO-001/PHASE-02
run() {
    printf '\n$'; printf ' %q' "$@"; printf '\n'
    "$@" 2>&1
    printf 'Exit Code: %s\n' "$?"
}
run bash -n vla_project/demo/physics/run.sh
run /usr/bin/python3 -B -c '
from pathlib import Path
for p in sorted(Path("vla_project/demo/physics").glob("*.py")):
    compile(p.read_bytes(), str(p), "exec")
    print(p)
'
run /usr/bin/python3 -B -c '
from pathlib import Path
from hashlib import sha256
root = Path("vla_project/outputs/VLA-DEMO-001")
manifest = root/"PHASE-01"/"SHA256SUMS"
archive = root/"PHASE-02"/"phase01-document-snapshot"
for line in manifest.read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    p = archive/name
    p = p if p.is_file() else Path(name)
    assert sha256(p.read_bytes()).hexdigest() == expected, p
print(f"PHASE-01 original files verified: {len(manifest.read_text().splitlines())}")
'
run bash "$e/../PHASE-01/baseline.sh" git
run /usr/bin/python3 -B -c '
import re, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1])
ports = set()
for p in root.glob("*/launch.log"):
    ports.update(re.findall(r"Connected to gazebo master @ .*?127\.0\.0\.1:(\d+)",p.read_text(errors="replace")))
for p in root.glob("*/command.log"):
    ports.update(re.findall("GAZEBO_MASTER_PORT=(\d+)",p.read_text()))
listeners = {row.split()[3].rsplit(":",1)[-1] for row in subprocess.check_output(["ss","-ltnH"],text=True).splitlines()}
active = sorted(ports & listeners)
print("observed Gazebo master ports:", ", ".join(sorted(ports)))
print("still listening:", active)
assert not active
' "$e"
run bash -c 'ps -eo pid,comm | awk '"'"'$2 ~ /gazebo|gzserver|gzclient|rviz|ros2|move_group/ {print; n++} END {print "matches=" n+0; exit(n>0)}'"'"
run date -Is
