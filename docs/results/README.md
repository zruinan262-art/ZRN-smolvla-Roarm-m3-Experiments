# Experimental results

After seven training rounds, SmolVLA has yet to pick up the red ball independently in simulation. Round six remains the reference.

![One finger contacts the ball at position E during a round-seven trial](RoArm_05_contact.png)

At E, one finger pushed the ball before the two fingers enclosed it.

| Question | Finding | Evidence |
|---|---|---|
| Did round seven improve grasping? | Both rounds approached within 50 mm at B and E. Neither achieved a pick. | [R6](../../experiments/M2-039/) · [R7](../../experiments/M2-042/) |
| Would a larger gap help? | The gripper opened farther but still missed the two sides of the ball. | [Gain study](../../experiments/M2-043/) |
| Why did pre-opening change the path? | The observed gripper angle influenced predictions for the other joints. | [Feedback](../../experiments/M2-044/) |
| Do images match joint feedback? | Fresh joint readings were sometimes paired with older frames. | [Timing](../../experiments/CAL-001/) |

The physical demonstrations use human guidance. The Bullet example uses the ball position and the LIBERO cube task uses scripted inverse kinematics. Their results are reported separately from autonomous policy trials.

[Trial data](../../experiments/M2-044/shifts.csv) · [Figure source](../../experiments/M2-044/plot.py) · [Reproduction](../quickstart/) · [Next steps](../research-plan/)

[Project documentation](../) · [Project home](../../README.md)
