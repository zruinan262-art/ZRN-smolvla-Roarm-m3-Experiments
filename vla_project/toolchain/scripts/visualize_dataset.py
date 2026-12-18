import argparse
import json
from pathlib import Path
import subprocess
import sys

import av
import pyarrow.parquet as pq
import rerun as rr
import rerun.blueprint as rrb

JOINTS = ("base", "shoulder", "elbow", "wrist", "roll", "gripper")


def run(root, episode, output):
    info = json.loads((root/"meta/info.json").read_text())
    metadata = pq.read_table(root/"meta/episodes/chunk-000/file-000.parquet",
                             filters=[("episode_index", "=", episode)]).to_pylist()
    if len(metadata) != 1:
        raise ValueError("Expected one episode metadata row")
    meta, = metadata
    rows = pq.read_table(root/"data/chunk-000/file-000.parquet",
                         filters=[("episode_index", "=", episode)]).to_pylist()
    rows.sort(key=lambda row: row["frame_index"])
    if len(rows) != meta["length"] or any(i != row["frame_index"] for i, row in enumerate(rows)):
        raise ValueError("Episode is incomplete")
    tasks = {row["task_index"]: row["task"] for row in pq.read_table(root/"meta/tasks.parquet").to_pylist()}
    rrd = output/f"episode-{episode:03}.rrd"
    rr.init("RoArm Pro recorded demonstration", recording_id=f"source-episode-{episode:03}")
    rr.save(rrd, default_blueprint=rrb.Blueprint(rrb.Vertical(
        rrb.Horizontal(rrb.Spatial2DView(origin="/front"), rrb.Spatial2DView(origin="/wrist")),
        rrb.TimeSeriesView(origin="/joints"), rrb.TextDocumentView(origin="/provenance"))))
    rr.log("/provenance", rr.TextDocument(f"Recorded human demonstration · Episode {episode}"), static=True)
    checkpoints = {0, len(rows)//2, len(rows)-1}
    evidence = {}
    for i, row in enumerate(rows):
        rr.set_time("episode_frame", sequence=i)
        rr.set_time("episode_time", duration=row["timestamp"])
        if i == 0 or row["task_index"] != rows[i-1]["task_index"]:
            rr.log("/task", rr.TextDocument(tasks[row["task_index"]]))
        for key, column in (("state","observation.state"), ("action","action")):
            for joint, value in zip(JOINTS, row[column], strict=True):
                rr.log(f"/joints/{joint}/{key}", rr.Scalars(value))
        if i in checkpoints:
            evidence[i] = dict(timestamp_s=row["timestamp"], state=row["observation.state"],
                               action=row["action"], task=tasks[row["task_index"]])
    maxima = {}
    for camera in ("front", "wrist"):
        key = f"observation.images.{camera}"
        prefix = f"videos/{key}"
        offset = meta[f"{prefix}/from_timestamp"]
        video = root/info["video_path"].format(video_key=key, chunk_index=meta[f"{prefix}/chunk_index"],
                                               file_index=meta[f"{prefix}/file_index"])
        i, max_error = 0, 0.0
        with av.open(str(video)) as reader:
            stream = reader.streams.video[0]
            reader.seek(round(offset/float(stream.time_base)), backward=True, stream=stream)
            for frame in reader.decode(video=0):
                image_time = float(frame.pts * frame.time_base) - offset
                if image_time < -0.001:
                    continue
                error = abs(image_time - rows[i]["timestamp"])
                if error > 0.001:
                    raise ValueError(f"{camera} frame {i} differs by {error}s")
                max_error = max(max_error, error)
                rr.set_time("episode_frame", sequence=i)
                rr.set_time("episode_time", duration=rows[i]["timestamp"])
                rgb = frame.to_ndarray(format="rgb24")
                if rgb.shape != (480,640,3):
                    raise ValueError(f"Unexpected image shape {rgb.shape}")
                rr.log(f"/{camera}/image", rr.Image(rgb).compress(jpeg_quality=85))
                if i in checkpoints:
                    name = f"ep{episode:03}-f{i:04}-{camera}.png"
                    frame.to_image().save(output/name)
                    evidence[i][camera] = {"image":name, "video_pts_s":image_time+offset, "error_s":error}
                i += 1
                if i == len(rows):
                    break
        if i != len(rows):
            raise ValueError(f"{camera} decoded {i} of {len(rows)} frames")
        maxima[camera] = max_error
    rr.disconnect()
    rerun = Path(sys.executable).with_name("rerun")
    for command in ("verify","stats"):
        with (output/f"rerun-{command}.log").open("w") as log:
            subprocess.run([str(rerun),"rrd",command,str(rrd)], stdout=log, stderr=subprocess.STDOUT, check=True)
    (output/"rerun.json").write_text(json.dumps({
        "episode":episode,"frames_per_camera":len(rows),"rrd_bytes":rrd.stat().st_size,
        "max_sync_error_s":maxima,"keyframes":evidence,"source":"RECORDED_HUMAN_DEMONSTRATION"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("episode", type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.dataset, args.episode, args.output)
