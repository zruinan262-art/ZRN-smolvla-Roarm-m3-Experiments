<a name="overview"></a>

# 01 · SmolVLA on a Low-Cost Robotic Arm

**Ruinan Zhang (张瑞楠)** · RoArm-M3-S · Vision-Language-Action Learning

I use a low-cost RoArm-M3-S robotic arm to study how a vision-language-action (VLA) model learns to pick up an object and place it in a tray.

I started with motion planning and simulation in ROS 2 and MoveIt 2. For the physical setup, I mounted one camera above the workbench and another on the wrist. I recorded demonstrations both by guiding the arm by hand and by controlling it with a smartphone, then converted the recordings to LeRobot format. Across seven rounds of SmolVLA fine-tuning, I varied the ball’s position and color and the wording of the instructions.

I evaluated the model through offline inference, closed-loop physics simulations and tests with the physical arm held stationary. I also built RoArm Lab on top of Hugging Face LeLab to visualize predicted actions, replay trajectories, compare models and calibrate the arm.

I’m investigating why the model struggles to grasp the ball. In particular, I study how visual input, joint feedback, inference noise and mechanical error affect the accuracy and robustness of the learned policy.

**Demo V4 is in progress.** My goal is for SmolVLA to control the physical arm throughout the task. Using both camera views, joint states and a natural-language instruction, the model will need to approach the ball, grasp it, lift it and place it in the white tray.

[Watch the physical demo](https://youtu.be/Vr7XlM8OX38) · [Project documentation](docs/) · [Explore RoArm Lab](#roarm-lab) · [Compare results](#experimental-results) · [Reproduce the analysis](#reproduce-the-analysis)

<a name="demonstrations"></a>

## 02 · Demonstrations

<table>
<tr>
<td width="33%" valign="top">
<a href="https://youtu.be/Vr7XlM8OX38"><strong>Demo V3 · Phone teleoperation</strong></a><br>
<a href="https://youtu.be/Vr7XlM8OX38"><img src="docs/demos/thumbnails/Demo_V3.png" width="100%" alt="Fixed and wrist camera views during smartphone teleoperation"></a><br>
I control the physical arm with a smartphone. A separate simulation shows a geometric controller picking up and placing the ball.
</td>
<td width="33%" valign="top">
<a href="https://youtu.be/gp4uGn0Yrf4"><strong>Demo V2 · Hand guidance</strong></a><br>
<a href="https://youtu.be/gp4uGn0Yrf4"><img src="docs/demos/thumbnails/Demo_V2.png" width="100%" alt="Recording images and joint angles as the operator guides the arm by hand"></a><br>
I guide the arm through a pick-and-place task by hand while the recorder logs camera images and joint angles together.
</td>
<td width="33%" valign="top">
<a href="https://youtu.be/B2ZB2kDi4x4"><strong>Demo V1 · Motion planning</strong></a><br>
<a href="https://youtu.be/B2ZB2kDi4x4"><img src="docs/demos/thumbnails/Demo_V1.png" width="100%" alt="Simulated arm and planned grasp trajectory in RViz"></a><br>
I plan a grasp with ROS 2 and MoveIt 2 and inspect the simulated motion in RViz.
</td>
</tr>
</table>

[Video archive and MP4 downloads](docs/demos/) · [My contributions and use of AI](docs/evidence/README.md#contributions)

<a name="roarm-lab"></a>

## 03 · RoArm Lab

I extended [Hugging Face LeLab](https://github.com/huggingface/leLab) to build RoArm Lab, a local application for replaying experiments, reviewing action predictions and calibrating the arm.

RoArm Lab displays recorded camera views alongside a 3D preview of the next five actions predicted by SmolVLA. **Motion on the physical arm stays disabled until calibration is complete and the arm passes its safety checks.**

### Single-step action review

Before sending a command to the arm, I can inspect the first action in a predicted sequence. The review combines both camera views with the predicted changes in all six joint angles. Forward kinematics estimates the resulting pose and how far the gripper would move, helping me spot potentially unsafe motions.

[See an annotated prediction](experiments/LELAB-006/)

<details>
<summary>View both camera feeds and the six joint predictions</summary>

![RoArm Lab showing two camera views, six joint angles and the first predicted action. Reviewing the prediction sends no motion commands.](docs/roarm-lab/step-review.png)

</details>

### Platform features

<table>
<tr>
<td width="50%" valign="top">
<strong>3D joint preview</strong><br>
<a href="docs/roarm-lab/joint-preview.png"><img src="docs/roarm-lab/joint-preview.png" width="100%" alt="Virtual joint controls and fingertip markers in the calibration view"></a><br>
Adjust each of the six joints independently and watch the arm pose, fingertips and tool center point (TCP) move in real time. This helps check joint mapping and calibrate the kinematic model.
</td>
<td width="50%" valign="top">
<strong>Grasp diagnostics</strong><br>
<a href="docs/roarm-lab/grasp-diagnostics.png"><img src="docs/roarm-lab/grasp-diagnostics.png" width="100%" alt="Gripper-to-ball distance, gripper opening and ball lift plotted over time"></a><br>
Compare the distance to the ball, the gripper opening and the ball’s height above the table on a shared timeline. Trace a failed grasp through approach, contact, closure and lift.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<strong>Model comparison</strong><br>
<a href="docs/roarm-lab/model-comparison.png"><img src="docs/roarm-lab/model-comparison.png" width="100%" alt="SmolVLA checkpoints evaluated at the same six ball positions"></a><br>
Compare fine-tuning rounds at the same six simulated ball positions. Check how closely each model approaches, when the gripper opens and closes, and whether it touches or grasps the ball. Compare those outcomes with offline prediction errors.
</td>
<td width="50%" valign="top">
<strong>Mechanical error analysis</strong><br>
<a href="docs/roarm-lab/kinematics.png"><img src="docs/roarm-lab/kinematics.png" width="100%" alt="Joint angle changes and estimated vertical motion as the gripper opens and closes"></a><br>
Use encoder readings and forward kinematics to estimate how far the end effector moves vertically as the gripper opens and closes. Examine how joint angles and arm extension relate to downward drift.
</td>
</tr>
</table>

[RoArm Lab methods and validation](experiments/LELAB-005/) · [GPU inference](experiments/M2-041/) · [Observation timing](experiments/M2-040/)

<a name="hardware"></a>
<a name="hardware-and-training-data"></a>

## 04 · Hardware and experimental setup

### Workbench and camera placement

I mounted the RoArm-M3-S at the edge of the workbench and arranged red, green and blue balls and a white tray on the tabletop. The fixed camera captures the whole arm, while the wrist camera shows the ball relative to the fingers. I use timestamps from the host computer to match both views to the six joint angles.

![Workbench overview and close-ups of the fixed camera, wrist camera and gripper pads](docs/hardware/images/RoArm_Hardware.png)

### Six ball positions in Bullet

I estimated six starting positions for the red ball from the locations where the gripper closed during demonstrations on the physical arm. Positions D, E and F are closer to the base. A, B and C are farther away. Each simulation starts with one red ball at one of these positions. The white tray stays in the same place.

![Perspective view of R6 at position E in Bullet and a top view showing all six positions, the robot base and the white tray](docs/hardware/images/RoArm_Bullet.png)

The left panel shows a frame from the R6 rollout at position E in M2-043. The overhead view on the right uses simulation coordinates. The physical positions still need to be calibrated on the workbench.

[Hardware and camera mounts](docs/hardware/) · [Scene coordinates](experiments/M2-037/scenes.json) · [Demonstration selection](experiments/M2-035/) · [Training method](experiments/M2-039/) · [ROS 2 setup](docs/ros2/)

<a name="experimental-results"></a>

## 05 · Experimental results

I used my phone to guide the RoArm-M3-S through the task of picking up a red ball and placing it in the white tray. I recorded both camera views and the joint angles, then used these demonstrations to train SmolVLA to choose its next action from the images, the arm’s pose and a language instruction.

### From imitation to autonomous grasping

I initially evaluated the model by measuring how closely its predicted actions matched the demonstrations. In early tests, a baseline that always predicted no movement achieved a lower average error. The demonstrations contained many pauses, so a model could miss the precise moments to open and close the gripper and still score well.

I then let SmolVLA control the simulated arm in Bullet. By moving the red ball to different starting positions, I could see whether the model could find it, grasp it and lift it.

### The gripper touched the ball and pushed it away

In the seventh round of fine-tuning, I trained the model to decide whether to open the gripper wider or keep the gap unchanged. In the wide view below, the gripper looks close to the ball. The close-up shows what went wrong. **One finger touched the ball and pushed it aside before the ball was between the two fingers.**

![Wide view and close-up of the same instant in simulation. Only one finger touches the red ball.](docs/results/RoArm_05_contact.png)

I suspected the gripper wasn’t opening far enough, so I made it open wider in simulation. Even when the gap was wider than the ball, the fingers still failed to line up on either side of it. I then tried opening the gripper earlier. That also changed the path the arm took toward the ball.

Controlled comparisons showed that the current gripper angle affects the actions SmolVLA predicts for the other five joints. I’m now studying how to coordinate those joints so the fingers reach opposite sides of the ball before closing.

### From simulation to the physical arm

After seven rounds of fine-tuning, SmolVLA has yet to grasp the red ball on its own in simulation. Round seven did not improve the timing of gripper opening, so I’m continuing with the round-six model (R6).

During stationary tests on the physical arm, I found that the computer sometimes paired fresh joint readings with older camera frames. I’m checking the timing of both cameras against the joint feedback so the images and the arm pose describe the same moment.

**I will enable motion only after calibration and safety checks are complete.** For the first supervised trial, I’ll place the ball at a fixed position and let R6 control the arm autonomously.

<details>
<summary>Explore the experiment records and data</summary>

[Demonstration selection](experiments/M2-035/) · [Early prediction baselines](docs/evidence/README.md#fine-tuning-and-prediction-error) · [Round six](experiments/M2-039/) · [Round seven](experiments/M2-042/) · [Gripper opening](experiments/M2-043/) · [Gripper feedback](experiments/M2-044/) · [Static hardware checks](experiments/CAL-001/)

</details>

<a name="reproduce-the-analysis"></a>

## 06 · Quick start and reproduction guide

I ran the [first arm simulation](vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/03_ENVIRONMENT.md) on [Ubuntu 22.04 LTS](https://releases.ubuntu.com/22.04/) under [WSL 2](https://learn.microsoft.com/en-us/windows/wsl/install) on Windows.

**You can start without a robot.** Recalculate the results in Python or run a simulated pick-and-place task on your CPU. Click any screenshot below to enlarge it.

### Software in action

<table>
<tr>
<td width="50%" valign="top">
<strong>ROS 2 Humble · MoveIt 2 · RViz</strong><br>
<a href="docs/demos/thumbnails/Demo_V1.png"><img src="docs/demos/thumbnails/Demo_V1.png" alt="RViz running on Ubuntu under WSL 2. A cyan line traces the planned path to a red cylinder." width="100%"></a><br>
I plan grasps with MoveIt 2 in ROS 2. In this RViz view, the cyan line shows the path of the gripper.<br>
<a href="https://docs.ros.org/en/humble/">ROS 2</a> · <a href="https://moveit.picknik.ai/humble/index.html">MoveIt 2</a> · <a href="https://github.com/ros2/rviz">RViz</a> · <a href="https://youtu.be/B2ZB2kDi4x4">Demo</a>
</td>
<td width="50%" valign="top">
<strong>OpenCV · Camera preview</strong><br>
<a href="docs/quickstart/opencv.png"><img src="docs/quickstart/opencv.png" alt="The OpenCV preview window playing the two views from Demo V3." width="100%"></a><br>
I use OpenCV to check the image and frame rate. The recording shows the same phone-controlled motion from the fixed camera on the left and the wrist camera on the right.<br>
<a href="https://github.com/opencv/opencv">OpenCV</a> · <a href="vla_project/m3s/camera/">Camera tools</a> · <a href="https://youtu.be/Vr7XlM8OX38">Video</a>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<strong>RoArm · Recording demonstrations</strong><br>
<a href="docs/evidence/teaching.jpg"><img src="docs/evidence/teaching.jpg" alt="The Demo V2 interface recording a hand-guided demonstration with joint feedback on the right." width="100%"></a><br>
I guide the arm by hand while the recorder captures camera frames and all six joint angles for training.<br>
<a href="https://youtu.be/gp4uGn0Yrf4">Video</a> · <a href="experiments/M2-030/">Collection log</a> · <a href="experiments/M2-035/">Data selection</a>
</td>
<td width="50%" valign="top">
<strong>LeRobot · SmolVLA</strong><br>
<a href="docs/evidence/policy.jpg"><img src="docs/evidence/policy.jpg" alt="A simulation from M2-030 with the second-round model. The gripper has yet to grasp the ball." width="100%"></a><br>
I organize the demonstrations with LeRobot and fine-tune SmolVLA to predict actions from images, joint angles and instructions. This simulation uses the second-round model.<br>
<a href="https://github.com/huggingface/lerobot">LeRobot</a> · <a href="https://huggingface.co/lerobot/smolvla_base">SmolVLA</a> · <a href="https://github.com/pytorch/pytorch">PyTorch</a> · <a href="experiments/M2-030/">Simulation log</a>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<strong>Bullet · Grasping the red ball</strong><br>
<a href="docs/quickstart/bullet.jpg"><img src="docs/quickstart/bullet.jpg" alt="The geometric controller closes the gripper in Bullet. The upper-right inset shows fingertip contact." width="100%"></a><br>
Bullet simulates contact and friction between the fingers and the ball. I use a geometric controller with access to the ball position to check whether the simulated gripper can lift it.<br>
<a href="https://github.com/bulletphysics/bullet3">Bullet</a> · <a href="examples/minimal_physics_grasp/">CPU example</a> · <a href="experiments/M2-037/">Trajectory replay</a>
</td>
<td width="50%" valign="top">
<strong>Python · Offline checks</strong><br>
<a href="docs/quickstart/checks.png"><img src="docs/quickstart/checks.png" alt="Linux terminal output from the three scripts that compare predictions, measure trajectory shifts and check replays." width="100%"></a><br>
The scripts use public tables to compare when two models open the gripper, measure how gripper angle affects the approach and regenerate the comparison plot.<br>
<a href="https://www.python.org/">Python</a> · <a href="experiments/LELAB-006/verify.py">Verification</a> · <a href="experiments/M2-044/plot.py">Plotting</a>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<strong>RoArm Lab · Step-by-step replay</strong><br>
<a href="docs/roarm-lab/step-review.png"><img src="docs/roarm-lab/step-review.png" alt="Local RoArm Lab interface showing both camera images and the first predicted action for a fixed ball position." width="100%"></a><br>
I added step-by-step replay to Hugging Face LeLab so I could inspect both camera views, joint states and model predictions at the same instant.<br>
<a href="https://github.com/huggingface/leLab/tree/1dcaf4204156b23a26cd4f464a63657b5b4a225d">LeLab source</a> · <a href="experiments/LELAB-005/">Replay method</a> · <a href="experiments/LELAB-006/">Experiment log</a>
</td>
<td width="50%" valign="top">
<strong>MuJoCo · robosuite · LIBERO</strong><br>
<a href="docs/quickstart/libero.jpg"><img src="docs/quickstart/libero.jpg" alt="Eight wrist views of a scripted pick-and-place task in LIBERO. The gripper picks up a red cube and releases it into a blue box." width="84%"></a><br>
I built a custom LIBERO task in which a scripted inverse kinematics controller moves a red cube into a blue box. This replay shows the sequence from the wrist camera.<br>
<a href="https://github.com/google-deepmind/mujoco">MuJoCo</a> · <a href="https://github.com/ARISE-Initiative/robosuite">robosuite</a> · <a href="https://github.com/Lifelong-Robot-Learning/LIBERO/tree/8f1084e3132a39270c3a13ebe37270a43ece2a01">LIBERO</a> · <a href="experiments/ROARM_LIBERO_001/">Task code</a>
</td>
</tr>
</table>

### Robot models and reproduction steps

The two simulation setups use different models of the RoArm-M3-S. Choose the files for the experiment you want to run.

| Experiment | Model files and sources |
|---|---|
| ROS 2 and Bullet | [Waveshare’s roarm_ws](https://github.com/waveshareteam/roarm_ws) provides the [joint definitions and dimensions](src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro) (URDF/Xacro) and [part meshes](src/roarm_main/roarm_description/meshes/roarm_m3/) (STL). RViz uses these files to display the arm. The Bullet example builds collision shapes from seven of the meshes. |
| MuJoCo and LIBERO | [The roarm_m3.xml file from armdoctor](https://github.com/SamKo88927/armdoctor/blob/53b42c5b0c383fbe5113f09104601fd147d685df/src/armdoctor/robots/roarm_m3.xml) contains a simplified MJCF model generated by [roarm-mcp 0.1.1](https://pypi.org/project/roarm-mcp/). The [cube task](experiments/ROARM_LIBERO_001/) uses simplified finger pads for contact. The wrist replay uses the manufacturer’s meshes to show the arm’s shape. |

The repository includes analysis scripts, experiment summaries, selected training code and simulation examples. **The full RoArm Lab application, raw demonstrations and R6 and R7 weights remain local.** None of the commands below connects to the physical arm.

<details>
<summary>Set up WSL, clone the repository and replay the recordings</summary>

#### Windows setup

Follow [Microsoft’s WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install) and select Ubuntu 22.04. In PowerShell, run `wsl -l -v` and check that Ubuntu shows version 2. For RViz and camera preview windows, check [Linux GUI application support](https://learn.microsoft.com/en-us/windows/wsl/tutorials/gui-apps). Skip this step if you already run Ubuntu natively.

![Demo V1 running in RViz under WSL 2, with the robot and target objects in the center and the detection results on the right.](docs/evidence/planning.jpg)

*Demo V1 on WSL 2. RViz shows the 3D scene in the center. The panels on the right show the simulated camera view and the detected objects.*

#### Get the project

Use a Linux terminal with [Git](https://git-scm.com/) and Python 3 installed. If you already have a copy, switch to the repository root. Start each example there.

```bash
git clone --depth 1 --branch ros2-humble https://github.com/zruinan262-art/ZRN-smolvla-Roarm-m3-Experiments.git
cd ZRN-smolvla-Roarm-m3-Experiments
```

#### Recalculate the results

These scripts require only the Python 3.9+ standard library. The first checks gripper opening, trajectory shifts and camera timing. The second regenerates `experiments/M2-044/paired.svg`. The third checks earlier predictions and tabletop collisions.

```bash
python3 experiments/LELAB-006/verify.py
python3 experiments/M2-044/plot.py
python3 experiments/LELAB-005/verify.py
```

#### Replay both camera views

On Ubuntu 22.04 with a graphical desktop, run the following commands to preview Demo V3. On a machine without a display, append `--headless` to the last command to check video decoding.

```bash
sudo apt update
sudo apt install python3-opencv python3-numpy python3-yaml
python3 vla_project/m3s/camera/camera_preview.py --video docs/demos/Demo_V3.mp4 --frames 362
```

#### Inspect actions from the first two training rounds

Start a local server from the repository root, then open the [action replay](http://127.0.0.1:8000/experiments/M2-016/) or the [training curves](http://127.0.0.1:8000/experiments/M2-016/loss.html). Both pages read archived data. Press Ctrl+C in the terminal to stop the server.

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

</details>

<details>
<summary>Run a CPU grasp simulation or load the other scenes</summary>

#### Pick up the red ball in Bullet

On Ubuntu 22.04, use the system Python 3.10 interpreter, NumPy, g++ and [libbullet-dev 3.06](https://packages.ubuntu.com/jammy/libbullet-dev). The gripper starts open above the ball. The geometric controller knows the ball’s position. The terminal reports lift height, hold time and whether the ball landed in the tray.

```bash
sudo apt update
sudo apt install g++ libbullet-dev python3-numpy
(
  cd examples/minimal_physics_grasp &&
  python3 run.py &&
  python3 verify.py
)
```

The script saves the trajectory and scores in `grasp-output/` under the [example directory](examples/minimal_physics_grasp/). For another run, choose a fresh directory name and pass it to both commands, for example `python3 run.py --out trial2` and `python3 verify.py trial2`.

To inspect actions a model previously predicted, follow [M2-037](experiments/M2-037/). This replays saved joint targets without running inference again.

#### Preview the arm in ROS 2

Install [ROS 2 Humble Desktop](https://docs.ros.org/en/humble/Installation/Ubuntu-Install-Debs.html) and run these commands in a graphical Ubuntu 22.04 session. Move the sliders to inspect each joint in RViz. The full planning demo in V1 also uses [MoveIt 2](https://moveit.picknik.ai/humble/index.html) and [MoveIt Task Constructor](https://github.com/moveit/moveit_task_constructor).

```bash
sudo apt install python3-colcon-common-extensions ros-humble-xacro ros-humble-joint-state-publisher-gui
source /opt/ros/humble/setup.bash
colcon build --packages-select roarm_description
source install/setup.bash
export ROARM_MODEL=roarm_m3
ros2 launch roarm_description display.launch.py
```

#### Place the cube in the box in LIBERO

Create a separate Python 3.10 environment with MuJoCo 2.3.7, robosuite 1.4.0 and the [LIBERO revision used in the experiment](https://github.com/Lifelong-Robot-Learning/LIBERO/tree/8f1084e3132a39270c3a13ebe37270a43ece2a01). Follow the [task setup instructions](experiments/ROARM_LIBERO_001/) to set `ROARM_LAB`, configure the dependencies and download the [MJCF file](https://github.com/SamKo88927/armdoctor/blob/53b42c5b0c383fbe5113f09104601fd147d685df/src/armdoctor/robots/roarm_m3.xml) separately. Then compare normal gripper closure with a control run that keeps the gripper open.

```bash
(cd experiments/ROARM_LIBERO_001 && python experiment.py evaluate)
```

The inverse kinematics script has access to the object poses. I’ve checked the revised file paths in the public version by inspecting the code only.

</details>

<details>
<summary>Model, dataset and software sources</summary>

- I use [LeRobot](https://github.com/huggingface/lerobot) to manage demonstrations and [PyTorch](https://pytorch.org/) to fine-tune [SmolVLA](https://huggingface.co/lerobot/smolvla_base). The repository includes [data conversion code](experiments/M2-007/code/convert.py), [round-six training components](experiments/M2-039/round6.py) and [round-seven results](experiments/M2-042/).
- For early offline tests, I used polrolnik2’s [Candy Pick & Place model](https://huggingface.co/polrolnik2/smolvla_roarm_m3_candy_pick_place/tree/e5c7ba30120e9607d23d64481b8ee7eee8fcf43a) and rtrtwrw’s [matching dataset](https://huggingface.co/datasets/rtrtwrw/roarm_m3_candy_pick_place/tree/b0f360f313dec836d91c4cdc6e825f6b14c29891). For the later red-ball experiments, I [recorded and screened my own demonstrations](experiments/M2-035/).
- RoArm Lab builds on [Hugging Face LeLab](https://github.com/huggingface/leLab/tree/1dcaf4204156b23a26cd4f464a63657b5b4a225d). That snapshot requires LeRobot 0.7.0. The existing offline inference process uses 0.6.2 in a separate environment. See the [integration notes](experiments/LELAB-005/).

</details>

[Research plan](docs/research-plan/) · [Experiment records](docs/evidence/) · [Experiment archive](experiments/)
