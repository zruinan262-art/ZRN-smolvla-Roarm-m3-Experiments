# M2-031 · Does the learned approach help?

**Study scope.** A local audit and simulation study on the M2-030 platform. The experimental unit is one scene, shared across arms. We distinguish a grasp from placement and a safety veto from a failed physical interaction. See the [stage-label audit](audit.md) and [locked design](protocol.md).

## What was compared

The historical controller comparison mixed a 0.5 mm pad in the policy trials with a later 0.3 mm reference run. The new study fixes the skin1 configuration in every arm. All use the 136 mm candidate, a 45 mm ball at 22.5 mm, 25 g assumed mass, effective inner-surface friction 1.0, 0.3 mm patches, 12,000 N/m normal stiffness and 10 N·s/m damping. Ball–table friction stays at 0.36. The base, basket, camera, solver, safety limits and initial posture are fixed. The 126.059 mm installation comparison belongs to the geometry audit only.

The [scene manifest](scenes.json) was sampled with NumPy generator seed 31030. Scene 0 was reserved for development and excluded. Thirty held-out scenes vary X by up to 6 mm and Y by up to 9 mm about the nominal center, with independent per-scene policy noise seeds. Each branch starts from the same pose in its paired scene. This is local robustness to small perturbations, not generalization to new workspaces.

- **A** uses privileged geometry from the start. **H** interpolates toward a fixed nominal pre-grasp joint waypoint over 20 references. H has no learned approach or scene-specific waypoint. Both H and hybrids use true distance for switching.
- **B** runs SmolVLA round 2 step 800, selected for its lower historical five-step MAE among the two fine-tuned candidates. Every second it receives the current rendered 256 × 256 front view, six-axis state and the original instruction in [initial.json](initial.json). Five 5 Hz references are produced per chunk using the original processor, action units and normalization. Inference used CPU float32, scene seed plus chunk index and batches of five. There was no training.
- **C–F** follow B exactly until the first 200 ms boundary with a distance strictly below the listed threshold and more than 30 mm improvement from the initial TCP distance. Reintegrated prefixes were compared sample by sample to B. A missed gate leaves the policy in charge until the deadline. The resulting identical outcomes under different gate rules are paired counterfactuals, never independent replications.
- **G** reconstructs the same 165 mm switch state including servo load and Bullet contact history. The complete C and G state arrays match. Counting only the suffix after the gate, 27/30 resulted in placement. This conditional diagnostic omits earlier command vetoes and does not independently validate a different controller. See [suffix results](conditional.csv).
- The servo and nominal solver run at 240 Hz. Unsupported rapid free fall uses 18 integration substeps for every controller. The primary baseline retains continuous geometric splines and force feedback while policy and waypoint targets update at 5 Hz. A secondary test addresses this update-rate difference. The maximum simulated time is 24 s for every arm. A geometry plan may finish early. Full-budget policy runs do not use a stagnation stop.

## Results on the 30 held-out scenes

| Arm | Approach ≤50 mm | Switched | Bilateral | Grasp | Placed (95% CI) |
|---|---:|---:|---:|---:|---:|
| A · Geometric feedback | 30 | — | 30 | 30 | 28/30 (78.7–98.2%) |
| B · Policy only | 1 | — | 0 | 0 | 0/30 (0.0–11.4%) |
| C · Policy → 165 mm | 30 | 30 | 30 | 23 | 21/30 (52.1–83.3%) |
| D · Policy → 100 mm | 4 | 5 | 3 | 2 | 0/30 (0.0–11.4%) |
| E · Policy → 50 mm | 1 | 1 | 1 | 1 | 0/30 (0.0–11.4%) |
| F · Policy → 25 mm | 1 | 0 | 0 | 0 | 0/30 (0.0–11.4%) |
| H · Fixed waypoint → 165 mm | 30 | 30 | 30 | 30 | 28/30 (78.7–98.2%) |

| Arm | Closest distance (mm) | Gain before switch (mm) | Model time (s) | Model share | Table veto | Joint veto | Completed plan (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 15.33 | — | 0.00 | 0.0% | 0 | 0 | 17.18 |
| B | 109.33 | — | 24.00 | 100.0% | 2 | 17 | — |
| C | 15.33 | 129.92 | 5.05 | 23.6% | 0 | 7 | 20.48 |
| D | 100.41 | 189.93 | 22.65 | 94.4% | 0 | 17 | — |
| E | 108.72 | 238.55 | 23.69 | 98.7% | 1 | 17 | — |
| F | 109.33 | — | 24.00 | 100.0% | 2 | 17 | — |
| H | 15.33 | 124.58 | 0.00 | 0.0% | 0 | 0 | 17.66 |


Counts use 30 as denominator. Continuous columns are means. The closest distance includes the whole rollout. Gain is conditional on switching. Model share is averaged within scenes. Completion is the end of a successful plan, including the rest interval. A dash denotes an inapplicable or empty subset. Veto counts can overlap. The physical placement pattern before applying any safety veto appeared in the following counts (these are **not accepted successes**) — A 28/30, B 0/30, C 27/30, D 0/30, E 0/30, F 0/30, H 28/30.

![Controller outcomes](figures/06_controllers.svg)

The mean paired difference in closing distance after 2 s (B minus H) was -9.08 mm (paired bootstrap interval -22.94 to 4.05 mm). A larger value favors the policy. This fixed-time measure limits bias from comparing different switch times. Each controller used the same simulated scene. H benefits from a known nominal workspace.

| Placement contrast | Left only | Right only | Difference (pp) | Bootstrap 95% (pp) | Exact paired p |
|---|---:|---:|---:|---:|---:|
| C minus H | 1 | 8 | -23.3 | [-40.0, -6.7] | 0.03906 |
| C minus A | 1 | 8 | -23.3 | [-40.0, -6.7] | 0.03906 |
| C minus B | 21 | 0 | +70.0 | [53.3, 86.7] | 9.537e-07 |
| D minus C | 0 | 21 | -70.0 | [-86.7, -53.3] | 9.537e-07 |
| E minus C | 0 | 21 | -70.0 | [-86.7, -53.3] | 9.537e-07 |
| F minus C | 0 | 21 | -70.0 | [-86.7, -53.3] | 9.537e-07 |

C versus H and C versus A are the main contrasts. Other pairs are exploratory. Intervals for single proportions use Wilson scores. Paired differences resample scenes 10,000 times with seed 31031. The exact two-sided McNemar test uses discordant pairs only. No multiplicity adjustment was applied. A bootstrap interval can collapse when all observed differences are zero. This cannot establish population equivalence. Negative findings apply to this checkpoint and setup.

![Safety and first unmet conditions](figures/07_outcomes.svg)

The fraction reaching the 24 s horizon was C 1/30, D 29/30, E 30/30, F 30/30. More restrictive gates can fail through lack of approach, lack of time after switching or both. These tests do not isolate the optimal switch distance. In the failure chart, “approach” means no proximity or contact, “contact” means proximity without touch, and “bilateral” means touch without two-sided force. The “safety” category includes proposed commands before clipping. See the individual traces summarized in [paired.csv](paired.csv).

## Update-rate sensitivity

After the primary protocol was frozen, an exploratory comparison sampled cubic pose references at 5 Hz in the geometry segments, rounded stage times upward to 200 ms boundaries, and retained the same 240 Hz force servo and 24 s budget. It reintegrated every geometry branch with a matched prefix. Runs without a geometry segment have identical inputs and were reused once. The new placement counts were A 22/30, B 0/30, C 16/30, D 0/30, E 0/30, F 0/30, H 22/30. This check changes reference interpolation and timing together. It is not a second independent sample. [Rate results](rate_sensitivity.csv)

## Reproduction levels

1. **Check published summaries.** Run the following in this directory with Python 3.10 or later. The commands use the standard library and write derived tables locally.

```sh
python3 stats.py
python3 verify.py
```

2. **Run physical simulation.** Follow the [minimal grasp instructions](../../examples/minimal_physics_grasp/). For a matched scene, run the following here with the same dependencies. Use a fresh output path. The runner compiles the kernel and checks decisions against the archived rows. Exact trajectory hashes can vary across platforms.

```sh
python3 replay.py --scene 0 --groups ABCDEFGH --out trial-0
```

The [simulated commands](simulated_actions.csv) are 31 sets of 120 generated absolute joint targets in radians, ordered by tick. These contain no measured demonstration trajectories. A and H require no model output. B–G replay outputs that were generated during the closed-loop study. Replaying commands on an altered scene does not test policy adaptation. The [rate sensitivity](rate_check.py) accepts a directory containing the original full physics runs and handover metadata, an output directory and scene numbers.

3. **Generate fresh policy actions.** This still requires the private fine-tuned action expert, its preprocessing statistics, the original single-view renderer and compatible LeRobot dependencies. The legacy [model runner](../../vla_project/smolvla/m2_030/modelrun.py) depends on local assets and a missing policy launcher. It is an archival source reference, not a standalone entry point. No model parameters or original robot dataset are distributed here.

## Data and figures

Run `python3 figures.py` here with NumPy and Matplotlib (tested with 1.21.5 and 3.5.1). All figures are exported as SVG and 220 dpi PNG. The [plotting script](figures.py) reads the following inputs.

| Figure | Evidence and scope |
|---|---|
| [1 · Pipeline](figures/01_pipeline.svg) | Recorded hardware and simulation paths in M2-016, M2-023–028 and M2-030–031. The diagram is descriptive. |
| [2 · Offline errors](figures/02_offline.svg) | [Per-predictor MAE](offline.csv) from M2-018 evaluation on 352 windows. |
| [3 · Geometry](figures/03_geometry.svg) and [4 · Episodes](figures/04_episodes.svg) | [Twelve paired FK traces summarized by episode](geometry.csv), from M2-029 mount and residual checks. |
| [5 · Friction](figures/05_friction.svg) | [M2-030 trials](../M2-030/trials.csv), three positions at each coefficient. Wilson intervals are descriptive for selected points. |
| [6 · Controllers](figures/06_controllers.svg) and [7 · Failures](figures/07_outcomes.svg) | [Summary](summary.csv), [paired differences](paired_differences.csv) and [outcome counts](outcomes.csv) from M2-031. |
| [8 · Trajectory](figures/08_trajectory.svg) | [Simulated skin1 time series](skin1.csv) at 60 Hz plus event boundaries from a 240 Hz trajectory. [Rescoring](rescore.csv) supplies the event times. |

For offline code inspection, [policy_batch.py](policy_batch.py) records the batched input and deterministic noise recipe. It requires the original bundle. The [historical re-evaluator](rescore.py) reads a local M2-030 directory with runs, policy logs and scores.csv. Pass an archive directory and a fresh output CSV as arguments. It does not use the archived pass flag as a decision input.

The [extraction script](extract.py) processes full private simulation logs. The public tables suffice to recompute comparisons and figures. The [original M2-030 results](../M2-030/) remain unchanged.

[Experiment archive](../) · [Project documentation](../../docs/)
