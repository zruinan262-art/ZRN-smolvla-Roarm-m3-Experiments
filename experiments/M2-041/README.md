# M2-041 · Can a local GPU sustain a 200 ms prediction interval?

[Overview](../../README.md) · [Input timing](../M2-040/) · [RoArm Lab integration](../LELAB-005/) · [Benchmark CSV](benchmark.csv)

**December 28, 2026.** Capturing the action computation in a CUDA Graph reduced mean offline latency from **538.09 to 204.67 ms** at the same mixed precision. The action graph matched the eager FP16 predictions on all 14 comparison windows. Only 13 of the 30 timed calls finished in under 200 ms.

![GPU mean and 95th-percentile latency in milliseconds, with a 200 ms reference line](latency.svg)

## What changed

I reused the [round-six checkpoint](../M2-039/) at step 1,821 with the wrist residual, input preprocessing and action normalization unchanged. Each call consumes one observation and produces five six-axis displacements. The five targets share the same starting state. Ten flow-matching steps run for every call.

An attempt to capture the visual prefix together with the action path failed on an image-mask operation. I kept the visual prefix eager, copied the current observation features and noise into fixed buffers and captured only the action expert and integration loop. Mixed precision keeps state and action projections, noise, integration and output conversion in FP32.

## Matched benchmark

| Run | Configuration | Mean (ms) | P95 (ms) | Peak allocated (MiB) | Max target difference from CPU (°) | Delta sign changes |
|---|---|---:|---:|---:|---:|---:|
| A | CPU FP32 | 3,268.65 | 3,352.86 | — | 0 | 0 |
| B | GPU FP32 | 572.24 | 649.71 | 1,794.66 | 0.0000820 | 0 |
| C | GPU mixed FP16 | 538.09 | 617.09 | 917.34 | 0.0344788 | 0 |
| D | GPU mixed BF16 | 523.34 | 581.33 | 917.34 | 0.1562406 | 2 |
| BG2 | FP32 action graph | 281.69 | 300.51 | 1,812.21 | 0.0000820 | 0 |
| **CG2** | **Mixed FP16 action graph** | **204.67** | **236.57** | **931.43** | **0.0344788** | **0** |

- **Timing.** Python 3.12, PyTorch 2.9.1, LeRobot 0.6.2, batch size one. Each configuration started in a fresh process. After an initial call and three warm-ups, 30 timed calls cycled over the same five EP-067 windows. A monotonic clock measured JPEG reading, preprocessing, transfers, synchronized inference and target reconstruction. Loading, graph setup, logging and device control were outside that interval. Peak allocation refers to the PyTorch allocator.
- **Numerics.** Five original image pairs and nine additional validation windows from EP-020, EP-021 and EP-023 shared saved noise across configurations. The additional nine used cached input tensors and were excluded from timing. They were selected for motion, so this comparison cannot estimate generalization. Each sign comparison uses the displacement relative to the observation. Both BF16 sign changes involved small values.
- **Limits.** Every configuration retained the same nominal J6 violation in EP-023. No configuration introduced another one. The [integration check](../LELAB-005/) preserves that failure.

Relative to this run's CPU baseline, CG2 was **15.97×** faster by mean latency. Relative to eager mixed FP16 it was **2.63×** faster. The second comparison isolates the change in execution path more closely.

## Separate repeat test

Across 100 additional CG2 calls, 72 finished in under 200 ms. The mean was 188.56 ms and P95 was 221.78 ms. The loop including logging ran at 4.93 Hz. One call differed slightly from its saved output, with a maximum difference of 0.000564°. No displacement changed sign in this repeat test.

The five predicted steps span one second of recorded motion at 5 Hz. Replanning from a fresh observation every 200 ms is a stricter requirement. The timing results and [observed image gaps](../M2-040/) leave that requirement unverified.

The [public audit](../LELAB-005/verify.py) recomputes both speedups and counts from the aggregate tables. Blank fields in the CSV denote an inapplicable measurement or a comparison that was omitted in the repeat run.

[Experiment archive](../) · [Project documentation](../../docs/)
