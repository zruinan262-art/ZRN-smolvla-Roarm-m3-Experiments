# Does the controller name affect a placement?

**Yes, in M2-030.** An explicit release phase was a necessary condition in the archived evaluator. Two identical physical trajectories could therefore receive different placement decisions. This finding does not rescue either archived standalone policy trial.

## Trace the decision

| Layer | Evidence in the archived source | Consequence |
|---|---|---|
| Command generation | [modelrun.py](../../vla_project/smolvla/m2_030/modelrun.py) uses POLICY for every learned command. A hybrid can call bridge and then pick. | Only the latter routine emits RELEASE. Standalone control cannot satisfy the old phase prerequisite. |
| Numerical integration | [arm30.py](../../vla_project/smolvla/m2_030/arm30.py) refines fast free fall only during RELEASE, REST or RETREAT. | The same free fall can be integrated at different rates. Changing labels only after a run cannot undo this effect. |
| Preliminary grasp score | The online score requires continuous elevated bilateral contact and checks safety. HOLD does not enable that predicate. | A pure policy can pass the original pickup test without a named HOLD. |
| Final placement | [assess.py](../../vla_project/smolvla/m2_030/assess.py) looks up RELEASE and requires its derived flag together with the older placement judge. | The named phase was an extra veto. HOLD filters the reported force and stationary duration, so those quantities are also sensitive to naming. |
| Safety | Raw model outputs were discovered by run name in the old scorer. Commands were clipped before the actuator and a saved chunk could include unused post-handoff actions. | A command veto need not indicate physical overtravel. Issued raw references, post-clipping references and measured positions are now checked separately. |
| Termination | The old policy loop could stop after five chunks if three seconds of joint change stayed below 0.002 rad. A triggered geometry sequence could continue beyond the model loop. | M2-031 uses one 24 s maximum with no stagnation exit. A completed geometry plan can finish earlier. |

## Falsification test

An isolated copy of each recorded array was passed to the original assessment function. Only the stage string was changed. For skin1, V16hybrid and V18hybrid, replacing all stages with POLICY, HOLD or an unrelated string changed 9/9 placement decisions from pass to fail. The two original pure trials still failed for all three interventions. The [counterfactual table](counterfactual.csv) describes repeated decisions on five trajectories, not 15 independent trials.

The new [scorer](../../examples/minimal_physics_grasp/evaluate.py) ignores names, task phase and action source. All 305 archived observations were rescored with the eight ambiguous contact runs kept outside acceptance. The remaining 297 yield the same 116 pickups and 62 placements with no per-record reversals. Both pure runs lacked a qualifying hold. Historic raw model checks use the available full output chunks. The archived trajectories retain the old phase-dependent integration. The new dynamics experiments remove that dependence.

## Physical evidence and acceptance

A trace starts with an ungrasped, stationary 45 mm ball at 22.5 mm. The evaluator uses the two finger bits and positive normal forces above 0.001 N. It measures unsupported contact at least 20 mm above the starting height, with at least two uninterrupted seconds, 3° of closing motion and at least 15 mm of TCP rise. It records relative ball motion in link 5. No post-hoc slip threshold was tuned.

For release it requires loss of contact, corroborating opening greater than 3° and no late recontact. The final second must show basket support, no finger contact, center offsets below 32 and 41 mm, center height within 1 mm of 26 mm and speed below 10 mm/s. A separate conservative 120 Hz contact / 5 Hz transport check requires bilateral contact for 0.4 s, lift, carriage over the rim above 72 mm and opening without renewed contact. The release detector cannot infer intention. Multiple grasp attempts are evaluated conservatively using the longest lifted interval.

The safety veto includes any guard interception, nonfinger collision, penetration over 0.5 mm, motor or J6 load violations and joint violations. The solver still enforces the 0.1 mm table guard. Unsafe commands are not permitted by the validator even if clipped. `physical_grasp` and `physical_place` identify event patterns before safety checks. Only `pick` and `placed` count as accepted successes. The first-failure table gives vetoes priority and therefore needs to be read alongside contact and lift counts. It does not provide a causal diagnosis of each failure.

## Access to information

The simulated policy receives the current rendered front view, measured joint state and instruction at the beginning of each five-action chunk. No recorded future images or future demonstration states are supplied. The model has no direct ball-coordinate channel. A learned chunk is open-loop for one second. A hybrid checks true TCP distance to the simulated ball after each 200 ms target. Its final controller sees the ball, the basket pose and contact feedback. The geometric and fixed-waypoint baselines know the work area. Offline corrected demonstrations use future segment information when smoothing and reversing recorded motion, so they cannot establish causal online policy performance.

The physical checker is independent of stage names. Robot response remains simplified, and trace-only audit cannot prove that every unseen command was safe. The historical full-chunk check and the prospective issued-command check have different scopes. No raw history was rewritten.
