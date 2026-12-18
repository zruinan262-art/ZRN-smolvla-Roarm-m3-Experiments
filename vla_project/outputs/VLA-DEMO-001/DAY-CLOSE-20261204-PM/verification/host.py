import json
from pathlib import Path

plain = {"rviz2","move_group","ros2_control_node","task_manager","truth_auditor","_ros2_daemon"}
named = {"mock_camera.py","detector_node.py","localizer.py","camera_node.py","control.launch.py",
         "node_main.py","start.bash","run-matrix.bash","ros2-daemon"}
rows, unreadable = [], 0
for p in Path("/proc").iterdir():
    if not p.name.isdecimal():
        continue
    try:
        args = [s.decode(errors="replace") for s in (p/"cmdline").read_bytes().split(b"\0") if s]
        comm = (p/"comm").read_text().strip()
    except OSError:
        unreadable += 1
        continue
    names = {Path(arg).name for arg in args if len(arg) <= 4096}
    hit = (names & (plain | named)) | ({comm} & plain)
    if "ros2" in names and "launch" in args:
        hit.add("ros2 launch")
    if not hit:
        continue
    status = (p/"status").read_text().splitlines()
    rows.append(dict(pid=int(p.name), roles=sorted(hit), state=next(
        line.split(":",1)[1].strip() for line in status if line.startswith("State:"))))
print(json.dumps(dict(matching_processes=rows,unreadable_or_exited=unreadable), indent=2))
