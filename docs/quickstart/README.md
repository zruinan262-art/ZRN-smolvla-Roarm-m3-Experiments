# Quick start

Neither route needs a robot or model weights. Start in Linux or WSL with Git and Python installed. If you already have the repository, start from its root.

```bash
git clone --depth 1 --branch ros2-humble https://github.com/zruinan262-art/ZRN-smolvla-Roarm-m3-Experiments.git
cd ZRN-smolvla-Roarm-m3-Experiments
```

## Recalculate the published results

Use Python 3.9 or newer. The first script checks opening, drift and observation timing. The second rebuilds the comparison plot. The third checks older predictions and clearance.

```bash
python3 experiments/LELAB-006/verify.py
python3 experiments/M2-044/plot.py
python3 experiments/LELAB-005/verify.py
```

[Trajectory comparison](../../experiments/M2-044/paired.svg) · [Report](../../experiments/M2-044/)

![Example output](checks.png)

## Run the red-ball example

On Ubuntu 22.04 the controller starts above the ball with its position supplied. It runs without SmolVLA.

```bash
sudo apt update
sudo apt install g++ libbullet-dev python3-numpy
(
  cd examples/minimal_physics_grasp &&
  python3 run.py &&
  python3 verify.py
)
```

Inspect the trajectory and scores under `examples/minimal_physics_grasp/grasp-output/`. Use a new directory for subsequent runs. See the [example](../../examples/) for details.

[Full setup](../../README.md#reproduce-the-analysis) · [ROS 2 model](../../src/) · [Results](../results/)

[Project documentation](../) · [Project home](../../README.md)
