# M2-017 through M2-030 · Evidence for the public snapshot

Run `python3 experiments/M2-030/verify.py` from the repository root. This standard-library check recomputes key counts from public summaries without starting a simulator or opening any device.

## From prediction to contact

- **M2-017–020** evaluated the third SmolVLA fine-tuning round. Its validation-selected step 600 produced 2.562° five-step joint MAE and failed all 120 dynamics trials. See [training and evaluation source](../../vla_project/smolvla/m2_018/).
- **M2-021–022** separated controller error from replay geometry. All 36 hand-assisted demonstrations reached within 50 mm, 33 touched the target and six reached simultaneous finger contact. None achieved stable grasp. The 15.93 mm historical penetration statistic belongs to that earlier cohort.
- **M2-023–027** introduced two-view recording and phone teleoperation. [Episode summaries](episodes.csv) combine host-paired sample counts from M2-027 with label counts after the M2-028 gripper audit and signed finger heights from M2-029. Layout names describe planned directions. The split counts original demonstrations, before segmentation.
- **M2-028** mapped opening to π minus the raw gripper feedback angle. Extending the offline range from 1.50 to 1.70732 rad recovered 214 transitions. The observed limit is not a physical safety rating. LeRobot v3 readback returned 2,956 training, 1,409 validation and 1,341 test frames per view configuration.
- **M2-029** placed the table at zero and the shoulder at 136 mm in the candidate. For the height-only comparison, shift the signed minimum by the shoulder-height difference, clip negative clearance to penetration and take the episode median. This does not account for flex, joint calibration or local mesh errors.
- **M2-030** compared force-bearing grasps with replay and learned actions. [Trial summaries](trials.csv) retain all 305 scored attempts, including eight early patch trials excluded because contact attribution was ambiguous. Only 297 rows are eligible. The 116 grasp and 62 placement passes include selected repeats, searches and diagnostic runs. A pooled rate would misrepresent controller performance.

## Reading the trial table

| Names | Meaning |
|---|---|
| skin1, check0–2, skin4 | Reference thin patch, fresh-scene repeats and 480 Hz check |
| check3–6 | Four position perturbations, four grasps and three placements |
| DA, DB, DC + episode suffix | Raw feedback, smoothed slower replay, and contact-triggered gripper correction with finite drives |
| lift + episode suffix | Frozen local pickup correction. Episodes 002, 020 and 024 passed in training, validation and test respectively. Returned to the pickup site. |
| V16 and V18 | Round 2 step 800 and round 3 step 600. Suffixes identify pure, smoothed, pickup prompt and hybrid runs. |
| sameStart | Matched geometric baseline with access to the ball position |

Use `pick` and `placed` for final decisions. Peak height alone can include a bounce. Times are seconds, forces are newtons, distances and pad thickness are millimeters. F and M denote fixed and moving fingers. The reference stationary vertical contact force averaged 0.245245 N against a simulated weight of 0.245250 N.

## Contact sensitivity

At 240 Hz, the three-position comparison yielded 0/3 placements at the original effective friction 0.51 and at 0.4, 1/3 at 0.6 and 3/3 at each of 0.8, 1.0, 1.2, 1.5 and 2.0. The 1.0 group reuses skin1. The 0.6 success did not survive the finer-step placement check. The lowest repeatable candidate was 0.8 under these conditions. The ball–table coefficient stayed at 0.36. The nominal contact stiffness and damping were 12,000 N/m and 10 N·s/m. Thickness trials covered 0.1, 0.3 and 0.5 mm. These are simulation assumptions, not measurements of tissue.

Selected [source snapshots](../../vla_project/smolvla/) document the analysis methods. They rely on local run directories, generated solver sources, models and recordings excluded from the public release. The summary verification script is standalone. The public tables contain no raw frames, joint sequences or policy weights.

[Experiment archive](../) · [Project documentation](../../docs/)
