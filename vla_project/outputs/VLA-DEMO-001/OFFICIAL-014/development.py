"""Exercise the same panel services in the isolated Mock development session."""
import os
from pathlib import Path
import subprocess
import sys
import time


root = Path(__file__).resolve().parent
evidence = Path(os.environ["ROARM_UI_EVIDENCE"])
status = 1
try:
    for _ in range(180):
        output = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
        windows = [line.split()[0] for line in output.splitlines()
                   if "official014.rviz" in line and "RViz" in line]
        if len(windows) == 1:
            os.environ["ROARM_TEST_GUI_WINDOW"] = windows[0]
            os.environ["ROARM_TEST_SCREEN_DIRECTORY"] = str(evidence)
            break
        time.sleep(0.5)
    else:
        raise RuntimeError("No unique OFFICIAL-014 RViz window")
    with (evidence / "graph-active.log").open("w") as log:
        for attempt in range(10):
            print(f"Graph discovery attempt {attempt + 1}", file=log, flush=True)
            graph = subprocess.run([sys.executable, str(root / "graph.py"), "active"], stdout=log,
                                   stderr=subprocess.STDOUT, timeout=10)
            if graph.returncode == 0:
                break
        else:
            raise RuntimeError("Expected Mock graph did not become ready")
    with (evidence / "development.log").open("w") as log:
        status = subprocess.run(
            [sys.executable, str(root / "interface_tests.py"), os.environ["ROARM_MULTI_TEST"]],
            stdout=log, stderr=subprocess.STDOUT,
        ).returncode
finally:
    (evidence / "development-exit").write_text(f"{status}\n")
sys.exit(status)
