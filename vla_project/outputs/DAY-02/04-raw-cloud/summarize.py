import csv
import json
from pathlib import Path
from statistics import median
import sys

root = Path(sys.argv[1])
data = json.loads((root / "inference.json").read_text())
samples = data["samples"]
assert len(samples) == 5
for index, row in enumerate(samples, 1):
    assert (row["seq"], row["kind"], row["shape"], row["dtype"], row["payload_bytes"], row["all_finite"]) == (
        index, "RAW_SYNTHETIC_ACTION", [1, 50, 32], "float32-le", 6400, True)
def med(key):
    return 1000 * median(row[key] for row in samples)
gpu = list(csv.reader((root / "gpu.csv").open()))
report = {
    "inference_first_ms": 1000 * samples[0]["inference_seconds"],
    "inference_hot_median_ms": 1000 * median(row["inference_seconds"] for row in samples[1:]),
    "end_to_end_median_ms": med("end_to_end_seconds"),
    "end_to_end_max_ms": 1000 * max(row["end_to_end_seconds"] for row in samples),
    "ping_including_ssh_channel_setup_ms": 1000 * data["ping_rtt_seconds"],
    "rtt_minus_cuda_median_ms": 1000 * median(row["rtt_seconds"] - row["inference_seconds"] for row in samples),
    "base64_encode_median_ms": med("base64_encode_seconds"),
    "base64_decode_and_verify_median_ms": med("payload_decode_verify_seconds"),
    "host_copy_median_ms": 1000 * median(row["gpu"]["host_copy_seconds"] for row in samples),
    "cuda_inference_allocated_peak_bytes": max(row["gpu"]["cuda_peak"] for row in samples),
    "cuda_inference_reserved_peak_bytes": max(row["gpu"]["cuda_peak_reserved"] for row in samples),
    "device_sample_peak_mib": max(int(row[1]) for row in gpu),
    "temperature_peak_c": max(int(row[3]) for row in gpu),
    "gpu_samples": len(gpu),
    "historical_local_comparison_ms": {"first": 520.52, "hot_median": 272.28},
}
print(json.dumps(report, indent=2))
