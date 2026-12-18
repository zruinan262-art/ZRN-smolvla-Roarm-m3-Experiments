"""Extract paired real video observations and audit visual calibration observability."""
import json
from pathlib import Path
import sys

import av
import cv2
import numpy as np
from PIL import Image, ImageDraw
import pyarrow.parquet as pq

from offline import CAMERAS, DATA, FPS
from sim_camera import render

FIT = (0, 12, 33)
HOLDOUT = (21, 46, 71)


def keyframes(rows):
    values = np.array([r["observation.state"] for r in rows])
    delta = np.abs(np.diff(values, axis=0))
    selections = {"initial": 0, "late": len(rows)-1, "early_motion_proxy": len(rows)//4,
                  "mid_motion_proxy": len(rows)//2, "late_motion_proxy": 3*len(rows)//4,
                  "j6_min_unlabeled": int(values[:, 5].argmin()),
                  "j6_max_unlabeled": int(values[:, 5].argmax())}
    for joint, name in [(1, "shoulder"), (2, "elbow"), (3, "wrist")]:
        selections[f"peak_{name}_step"] = 1+int(delta[:, joint].argmax())
    return selections


def decode(video, wanted):
    with av.open(str(video)) as clip:
        stream = clip.streams.video[0]
        for tick in sorted(wanted):
            target = tick / FPS
            clip.seek(int(target / stream.time_base), stream=stream, backward=True)
            for frame in clip.decode(video=0):
                timestamp = float(frame.pts * frame.time_base)
                if abs(timestamp - target) < .001:
                    yield tick, timestamp, frame.to_ndarray(format="rgb24")
                    break
                if timestamp > target + .001:
                    raise ValueError(f"Missing frame at {target}")
            else:
                raise ValueError(f"End of video before {target}")


def largest_dark_component(rgb, camera):
    # Candidate silhouette only. Restrict the search to the expected base/gripper region.
    x0, y0, x1, y1 = (205, 0, 450, 170) if camera == "front" else (105, 270, 555, 480)
    region = cv2.cvtColor(rgb[y0:y1, x0:x1], cv2.COLOR_RGB2GRAY)
    mask = (region < 72).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    count, _, stats, centers = cv2.connectedComponentsWithStats(mask)
    if count < 2:
        return {"confidence": "LOW", "status": "NO_COMPONENT"}
    index = 1 + int(stats[1:, cv2.CC_STAT_AREA].argmax())
    x, y, w, h, area = map(int, stats[index])
    boundary = x <= 1 or y <= 1 or x+w >= region.shape[1]-1 or y+h >= region.shape[0]-1
    return {"confidence": "LOW", "status": "ROI_EDGE_TRUNCATED" if boundary else "UNLABELED_DARK_COMPONENT",
            "bbox_xywh": [x+x0,y+y0,w,h], "center_xy": (centers[index]+[x0,y0]).tolist(),
            "touches_roi_edge": boundary, "area_px": area}


def main(out):
    out.mkdir(exist_ok=False)
    table = pq.read_table(DATA / "data/chunk-000/file-000.parquet")
    episodes = {r["episode_index"]:r for r in
                pq.read_table(DATA / "meta/episodes/chunk-000/file-000.parquet").to_pylist()}
    records = {}
    for episode_id in FIT + HOLDOUT:
        entry = episodes[episode_id]
        rows = table.slice(entry["dataset_from_index"], entry["length"]).to_pylist()
        for label, idx in keyframes(rows).items():
            row = rows[idx]
            if row["episode_index"] != episode_id or row["frame_index"] != idx:
                raise ValueError("Episode metadata mismatch")
            r = records.setdefault((episode_id, idx), {
                "episode":episode_id,"frame":idx,"split":"fit_candidate" if episode_id in FIT else "holdout",
                "timestamp_s":row["timestamp"],"state":row["observation.state"],"action":row["action"],
                "task_index":row["task_index"],"selection_labels":[],"views":{}})
            r["selection_labels"].append(label)

    info = json.loads((DATA / "meta/info.json").read_text())
    for camera in CAMERAS:
        key = f"observation.images.{camera}"
        by_video = {}
        for sample in records.values():
            meta = episodes[sample["episode"]]
            prefix = f"videos/{key}"
            offset = meta[prefix+"/from_timestamp"]
            tick = round((offset + sample["timestamp_s"])*FPS)
            path = DATA / info["video_path"].format(video_key=key, chunk_index=meta[prefix+"/chunk_index"],
                                                    file_index=meta[prefix+"/file_index"])
            by_video.setdefault(path, {})[tick] = (sample, offset)
        for video, wanted in by_video.items():
            for tick, pts, rgb in decode(video,wanted):
                sample, offset = wanted[tick]
                delta = abs(pts-offset-sample["timestamp_s"])
                if delta > .001 or rgb.shape != (480,640,3):
                    raise ValueError("Unsynchronized or invalid RGB shape")
                name = f"ep{sample['episode']:02}-f{sample['frame']:04}-{camera}.png"
                Image.fromarray(rgb).save(out / name)
                sample["views"][camera] = {"image":name,"pts_s":pts,"offset_s":offset,"residual_s":delta,
                                           "proposal": largest_dark_component(rgb,camera)}
    for sample in records.values():
        if set(sample["views"]) != set(CAMERAS):
            raise ValueError("Missing paired views")
    ordered = sorted(records.values(),key=lambda item:(item["episode"],item["frame"]))
    for ep in FIT+HOLDOUT:
        frames = [r for r in ordered if r["episode"] == ep]
        sheet = Image.new("RGB",(640,262*len(frames)),(22,22,22))
        annotation = ImageDraw.Draw(sheet)
        for row, entry in enumerate(frames):
            for col, camera in enumerate(CAMERAS):
                y = row*262
                view = entry["views"][camera]
                image = Image.open(out/view["image"]).resize((320,240))
                overlay = ImageDraw.Draw(image)
                if "bbox_xywh" in view["proposal"]:
                    x,b,w,h = (v/2 for v in view["proposal"]["bbox_xywh"])
                    overlay.rectangle((x,b,x+w,b+h),outline="yellow",width=2)
                sheet.paste(image,(320*col,y+22))
                annotation.text((320*col+4,y+4),f"Ep {ep}  f{entry['frame']} / {camera} / LOW confidence",fill="white")
        sheet.save(out/f"ep{ep:02}-contact.png")
    # A legitimate comparison of camera composition only. Virtual frames use one uncalibrated pose.
    example = records[(HOLDOUT[0],0)]
    grid = Image.new("RGB",(1280,1016),(22,22,22))
    text = ImageDraw.Draw(grid)
    for col, camera in enumerate(CAMERAS):
        for row, (label,image) in enumerate([
            ("Held-out real frame",Image.open(out/example["views"][camera]["image"])),
            ("Uncalibrated generic M3 scene",render(camera)),
        ]):
            grid.paste(image,(col*640,row*508+28))
            text.text((col*640+5,row*508+6),f"{label} / {camera}",fill="white")
    grid.save(out/"real-generic-comparison.png")
    (out/"keyframes.json").write_text(json.dumps({
        "fit_episodes":FIT,"holdout_episodes":HOLDOUT,"semantic_labels":"STATE_SELECTED_PROXIES",
        "task":pq.read_table(DATA/"meta/tasks.parquet").to_pylist(),
        "keyframes":ordered,
    },indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
