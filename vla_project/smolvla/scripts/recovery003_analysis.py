"""Evaluate whether the observed silhouettes support a calibration."""
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

from sim_camera import CAMERAS
from sim_adapter import DESCRIPTION, WORKSPACE, joint_audit


def pixel_proxy(rows):
    # Projected component width is tested as a falsifiable surrogate, not a jaw measurement.
    width = np.array([r["views"]["wrist"]["proposal"]["bbox_xywh"][2] for r in rows])
    state = np.array([r["state"][5] for r in rows])
    return state, width


def regress(entries):
    angle,width = pixel_proxy(entries)
    design = np.column_stack([np.ones(len(angle)),angle])
    return np.linalg.lstsq(design,width,rcond=None)[0]


def pixel_metrics(rows, coeff):
    state,width=pixel_proxy(rows)
    fitted=coeff[0]+coeff[1]*state
    error=width-fitted
    return {"samples":len(rows),"rmse_px":float(np.sqrt(np.mean(error**2))),
            "mae_px":float(np.mean(np.abs(error))),
            "correlation":float(np.corrcoef(state,width)[0,1]),
            "width_px_range":[int(np.min(width)),int(np.max(width))]}


def pose_comparison(out, holdout):
    src = (WORKSPACE / "vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/"
           "vision/feedback_fk.py")
    spec = importlib.util.spec_from_file_location("visual_diagnostic_fk", src)
    fk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fk)
    names = [j["candidate_joint"] for j in joint_audit()]
    chains = [fk.chain_from_urdf(DESCRIPTION, f"link{i}") for i in range(1,6)]
    chains.append(fk.chain_from_urdf(DESCRIPTION, "hand_tcp"))
    chains.append(fk.chain_from_urdf(DESCRIPTION, "gripper_link"))
    eye=np.array([.49,-.6,.8])
    fwd=np.array([.13,0,.19])-eye
    fwd/=np.linalg.norm(fwd)
    right=np.cross(fwd,[0,0,1])
    right/=np.linalg.norm(right)
    up=np.cross(right,fwd)
    selected=[max((x for x in holdout if x["episode"]==ep),key=lambda x:abs(x["state"][2]-1.57))
              for ep in sorted({x["episode"] for x in holdout})]
    grid=Image.new("RGB",(1280,508*len(selected)),(29,29,29))
    draw=ImageDraw.Draw(grid)
    records=[]
    for row,sample in enumerate(selected):
        q=np.asarray(sample["state"])
        positions=dict(zip(names,q,strict=True))
        points=np.array([fk.fk(chain,positions)[:3,3] for chain in chains])
        relative=points-eye
        depth=relative@fwd
        if np.any(depth<=0):
            raise ValueError("Hypothesis FK behind diagnostic view")
        xy=np.column_stack([320+650*(relative@right)/depth,240-650*(relative@up)/depth])
        canvas=Image.new("RGB",(640,480),(216,218,215))
        lines=ImageDraw.Draw(canvas)
        lines.line([tuple(p) for p in xy[:6]],fill=(18,60,85),width=8)
        lines.line([tuple(xy[4]),tuple(xy[-1])],fill=(144,63,22),width=5)
        for n,(x,y) in enumerate(xy):
            lines.ellipse((x-5,y-5,x+5,y+5),fill="white",outline="#203840")
            lines.text((x+7,y+4),("TCP" if n==5 else "J6 mount" if n==6 else f"J{n+1}"),fill="black")
        y=row*508
        draw.text((5,y+7),f"Held-out Front / Episode {sample['episode']} frame {sample['frame']}",fill="white")
        draw.text((645,y+7),"Generic M3 FK / raw-as-radians hypothesis / arbitrary camera",fill="white")
        grid.paste(Image.open(out/sample["views"]["front"]["image"]),(0,y+28))
        grid.paste(canvas,(640,y+28))
        records.append({"episode":sample["episode"],"frame":sample["frame"],
                        "raw_as_rad":q.tolist(),"fk_points_m":points.tolist()})
    grid.save(out/"holdout-fk-hypotheses.png")
    return records


def main(out):
    index=json.loads((out/"keyframes.json").read_text())
    rows=index["keyframes"]
    fit=[r for r in rows if r["split"]=="fit_candidate"]
    hold=[r for r in rows if r["split"]=="holdout"]
    coef=regress(fit)
    baseline=np.array([pixel_proxy(fit)[1].mean(),0])
    per_episode={}
    for episode in index["fit_episodes"]+index["holdout_episodes"]:
        selected=[r for r in rows if r["episode"]==episode]
        per_episode[str(episode)]=pixel_metrics(selected,coef)
    leave_one_out={str(ep):regress([r for r in fit if r["episode"]!=ep]).tolist()
                   for ep in index["fit_episodes"]}

    # Joint FK above a fixed base cannot change the base's 3D coordinates.
    # A base-only correspondence thus has zero derivatives for arm/hand parameters.
    static_base_jacobian=np.zeros((2*len(rows),6))
    # Demonstrate an exact camera/world yaw gauge for moving chain points.
    # If the robot pose is yawed by R, the adjusted camera C R^-1 gives identical images.
    yaw=.31
    rotation=np.array([[np.cos(yaw),-np.sin(yaw),0],[np.sin(yaw),np.cos(yaw),0],[0,0,1]])
    points=np.array([[.2,.03,1],[.1,-.02,.9],[-.1,.04,.8]]).T
    before=555*points[:2]/points[2]
    after_points=rotation.T@(rotation@points)
    after=555*after_points[:2]/after_points[2]
    result={
        "confidence":"LOW","controller_commands":0,"accepted_motion_landmarks":0,
        "physical_mapping":"NOT_VERIFIED","camera_and_joint_calibration":"NON_UNIQUE",
        "candidate_render_cameras_not_fitted":CAMERAS,
        "holdout_fk_diagnostic":pose_comparison(out,hold),
        "fit_episode_ids":index["fit_episodes"],"holdout_episode_ids":index["holdout_episodes"],
        "component_edge_count":{camera:sum(r["views"][camera]["proposal"].get("touches_roi_edge",False)
                                          for r in rows) for camera in ("front","wrist")},
        "max_timestamp_residual_s":max(v["residual_s"] for r in rows for v in r["views"].values()),
        "base_only_joint_jacobian_rank":int(np.linalg.matrix_rank(static_base_jacobian)),
        "synthetic_yaw_gauge_max_px_difference":float(np.max(np.abs(before-after))),
        "j6_exploratory_width_proxy":{
            "coefficients_intercept_px_and_px_per_raw_unit":coef.tolist(),
            "fit":pixel_metrics(fit,coef),"holdout":pixel_metrics(hold,coef),
            "holdout_fit_mean_baseline":pixel_metrics(hold,baseline),
            "per_episode":per_episode,"leave_one_fit_episode_out_coefficients":leave_one_out,
            "physical_open_close_threshold":"NOT_VERIFIED",
        },
        "reprojection_error_px":"NOT_VERIFIED_NO_VALID_MOTION_CORRESPONDENCE",
        "prior_full_corpus_candidates":"../SMOL-005-RECOVERY-002/mapping-candidates.json",
    }
    print(json.dumps(result["j6_exploratory_width_proxy"],ensure_ascii=False))
    (out/"visual-calibration.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
