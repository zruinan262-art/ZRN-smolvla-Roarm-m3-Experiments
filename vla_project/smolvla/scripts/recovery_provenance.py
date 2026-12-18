"""Match published GHOST fixture and replay commands to the pinned training dataset."""
import csv
import hashlib
import io
import json
from urllib.request import urlopen

import numpy as np
import pyarrow.parquet as pq

from offline import DATA, ROOT
from sim_adapter import FEATURES

REVISION = "768bddde76ea1709f50eb0af94cfdc82481a8b45"
BASE = f"https://raw.githubusercontent.com/ghostpai/ghostpai.github.io/{REVISION}/"
PATHS = ("paired/roarm_m3_pro_trajectories/fixtures/fake_clean.csv",
         "paired/roarm_m3_pro_trajectories/replay_logs/fake_clean_replay.csv")
TOLERANCE = 1e-6


def main():
    table = pq.read_table(DATA / "data/chunk-000/file-000.parquet",
                          columns=["episode_index", "frame_index", "observation.state", "action"])
    episode = table["episode_index"].to_numpy()
    frame = table["frame_index"].to_numpy()
    action = np.array(table["action"].to_pylist())
    state = np.array(table["observation.state"].to_pylist())
    keys = ["cmd_" + name.split(".")[0] for name in FEATURES]
    matches = []
    for path in PATHS:
        url = BASE + path
        with urlopen(url, timeout=15) as stream:
            payload = stream.read(2_000_000)
        trace = list(csv.DictReader(io.StringIO(payload.decode())))
        commands = np.array([[float(row[key]) for key in keys] for row in trace])
        starts = np.flatnonzero(np.max(np.abs(action - commands[0]), axis=1) <= TOLERANCE)
        full = []
        for start in starts:
            end = start + len(commands)
            if end > len(action) or episode[start] != episode[end - 1]:
                continue
            error = float(np.abs(action[start:end] - commands).max())
            if error <= TOLERANCE:
                full.append({"episode": int(episode[start]), "first_episode_frame": int(frame[start]),
                             "last_episode_frame": int(frame[end - 1]), "first_dataset_row": int(start),
                             "rows": len(commands), "max_abs_error": error})
        sent = np.array([[float(row[key.replace("cmd_", "sent_", 1)]) for key in keys] for row in trace])
        matches.append({"url": url, "sha256": hashlib.sha256(payload).hexdigest(),
                        "row_matches": full, "cmd_vs_sent_max_abs": float(np.abs(commands - sent).max())})
    if not all(len(x["row_matches"]) == 1 for x in matches):
        raise ValueError("Expected a unique complete match per source")
    out = ROOT / "outputs/SMOL-005-RECOVERY-001-provenance"
    out.mkdir(exist_ok=False)
    tick = 2 * np.pi / 4096
    grids = {}
    for key, values in [("state", state), ("action", action)]:
        tick_values = values / tick
        grids[key] = {
            "share_within_0_002_ticks": (np.abs(tick_values - np.rint(tick_values)) <= .002).mean(axis=0).tolist(),
            "max_fractional_tick_error": np.abs(tick_values - np.rint(tick_values)).max(axis=0).tolist(),
        }
    (out / "source-match.json").write_text(json.dumps({
        "revision": REVISION, "column_order": keys, "tolerance": TOLERANCE, "matches": matches,
        "radian_encoder_grid_hypothesis": {"step": tick, "data": grids},
        "controller_commands": 0,
    }, indent=2, allow_nan=False) + "\n")
    print(matches)


if __name__ == "__main__":
    main()
