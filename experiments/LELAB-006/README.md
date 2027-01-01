# LELAB-006 · Review the first predicted step

[Overview](../../README.md) · [Earlier lab checks](../LELAB-005/) · [Physical calibration](../CAL-001/) · [Verification code](verify.py)

**January 1, 2027 · Archived observations.** I added a review page to RoArm Lab so that I can inspect a single proposed movement before deciding whether to keep the prediction for analysis. The page records a decision without sending motion commands.

[![Two recorded camera views, six joint predictions, nominal rounding warnings and a disabled motion button](../../docs/roarm-lab/step-review.png)](../../docs/roarm-lab/step-review.png)

## Reading the screenshot

The frame comes from demonstration EP065, slot 16, at position B. It contributed to training. The round-six model predicts five six-axis displacements from the same observation. Adding the first displacement to the observed angles gives the first target. Summing the five rows would change the meaning of the output.

The largest requested joint change is only 2.129°, yet the model of the fixed finger predicts a **16.5 mm descent**. The nominal firmware conversion removes the tiny J4 change and reverses the sign of an even smaller J5 change. These are predictions from a rounding model. The arm did not execute them.

## What I checked

| Check | Outcome |
|---|---|
| Recorded inputs | 1,517 distinct two-camera pairs checked, including seven EP065 frames |
| CPU replay | All 14 reference windows matched their archived predictions |
| Missing wrist image | Confirmation stayed disabled until both images loaded |
| Browser review | Separate accept and reject paths recorded decisions. No physical command was sent. |

The real controller remains disconnected. The display separates controller availability, device acceptance and proposal-specific warnings. A record of approval cannot be reused as a motion command.

## Fixed-position follow-up

At the January 1 pause, 181 of 2,085 planned window–seed evaluations had results. The plan covers 708 windows at two seeds and 223 of those windows at three additional seeds. Of the 708 windows, 525 are training examples and 183 come from a single previously used validation demonstration. I have withheld aggregate performance claims until the matched comparison is complete.

## Public code

Run `python3 experiments/LELAB-006/verify.py` from the repository root. It checks paired opening decisions, gain trials, matching keys, trajectory shifts and the static timing totals. The [plot script](../M2-044/plot.py) renders the figure from the derived table. Both use the Python standard library. The live application, private recordings, device configuration and weights remain local.

[Experiment archive](../) · [Project documentation](../../docs/)
