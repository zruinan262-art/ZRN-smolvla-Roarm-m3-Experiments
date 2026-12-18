"""只汇总已产生的 001 离线证据。首次编目后仅核验，绝不调用设备、推理或训练。"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import unquote, urlsplit
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

import archive
from common import BASE, DEMO, ID, JOINTS, LOCK, MANIFEST, OUT, PROJECT, RUN, TASK, VLA, digest, inside, read, sha, write
from protocol import REAL, SYN, require
from compare import validate

HERE = Path(__file__).resolve().parent
SUMS = MANIFEST/"SHA256SUMS.txt"
ACCEPT = MANIFEST/"acceptance.json"
CAP = OUT.parent/"capture-browser-009"
MOCK = OUT/SYN
BUDGET = MOCK/"budget-44420a529f"
SYN_RUN = PROJECT/"runs"/SYN/RUN
DS = PROJECT/"datasets"
FILES = set()
KNOWN = {}


def evidence(file):
    data = read(file)
    require(all(data.get(k) == v for k,v in LOCK.items()) and data.get("weight_updates",0) == 0, str(file))
    FILES.add(file)
    return data


def known(path, value):
    require(path.is_file() and re.fullmatch("[0-9a-f]{64}", value), str(path))
    require(KNOWN.setdefault(path,value) == value, "DIGEST_CONFLICT")
    FILES.add(path)


def files_below(folder, glob="*"):
    FILES.update(f for f in folder.glob(glob) if f.is_file())


def history():
    audit = evidence(OUT/"audit.json")
    coverage = evidence(OUT/"coverage.json")
    sessions = audit["sessions"]
    require([(s["camera"]["samples"],s["feedback"]["samples"]) for s in sessions]==[(10382,532),(1879,97)],
            "ARCHIVE_COUNTS")
    for item in sessions:
        data = item["image_integrity"]
        require(data["decoded_valid"]==data["indexed"]==item["camera"]["samples"] and data["hash_matches_prior"]
                and not data["invalid_indices"] and item["training_episodes"]==item["sent_action_rows"]==0,
                "ARCHIVE_INTEGRITY")
        require(read(OUT/"quarantine"/(item["session"]+".json"))["rejection"]==item["rejection"], "QUARANTINE")
    require(audit["training_episodes"]==coverage["target_count"]==coverage["valid_training_pairs"]==0 and
            coverage["classification"]=="PARTIAL_DEMO" and coverage["action_status"]=="ACTION_LABEL_UNAVAILABLE"
            and sessions[0]["phone"]["total"]==129 and len(sessions[0]["diagnostic_predictions"])==5,
            "LABEL_PROVENANCE")
    inventory=evidence(OUT/"inventory/capture-fddf2961.json")
    require(inventory["summary"]["attempts"]==0 and read(OUT/"profile.unready.json")["safety_reviewed"] is False,
            "CAPTURE_SCOPE")
    return dict(frames=12261,states=629,main_frames=10382,main_states=532,phone_events=129,
             main_nearest_rgb=sessions[0]["states_with_image_50ms"],main_nearest_feedback=sessions[0]["frames_near_state_50ms"],
             new_capture=inventory["summary"],**{k:coverage[k] for k in ("manual_success","classification",
             "complete_manual_demonstrations","autonomous_success_rate","valid_training_pairs","action_status")})


def software():
    counts=[]
    for file,n in [(MOCK/"tests-fb7fe110.json",57),(BUDGET/"results.json",12)]:
        result=evidence(file)
        require(result["kind"]==SYN and result["passed"] and result["count"]==len(set(result["tests"]))==n,
                "REGRESSION_FAILURE")
        counts.append(n)
    app=evidence(MOCK/"append-6e3114fa74.json")
    rec=read(CAP/"capture-ui.json")
    require(app["passed"] and app["ready_windows"]==[True]*6 and app["fragmented_packets"]==[6,31,73],
            "STREAM_TEST")
    for doc in (app,rec):
        state=doc["result"]
        require(state["kind"]==SYN and state["status"]=="已复读验收" and state["result"]["passed"]
                and state["result"]["unconfirmed"]==120 and not state["can_demonstrate"]
                and len(state["streams"])==4 and all(r["n"]==120 and not r["gaps"] for r in state["streams"].values()),
                "CAPTURE_UI")
    ui=read(OUT/"viewer-ui.json")
    delta=read(OUT/"ui-delta.json")
    require(ui["ok"] and delta["ok"] and len(ui["passed"])==8 and ui["video"][0][2]>535
            and not any(r[k] for r in (ui,delta,rec) for k in ("external","errors")), "BROWSER_RESULT")
    require(not any(DS.glob("*/*/READY.json")) and not any((PROJECT/"runs/TRAIN_LOCAL").glob("*/plan.json")),
            "OUT_OF_SCOPE_RUN")
    return dict(unit_tests=counts[0],simulated_budget_tests=counts[1],fragmented_packets=app["fragmented_packets"],
                simulated_streams=4,unconfirmed_per_stream_test=120,browser_tests=ui["passed"],
                targeted_checks=delta["checks"],browser_external_requests=0)


def dataset():
    env=read(MANIFEST/"environment.json")
    require(env["source"]=="8352ca62" and env["lerobot"]=="0.6.2" and len(env["source_check"])==5 and
            all(x["matches_source"] for x in env["source_check"].values()),"LEROBOT_SOURCE")
    results={}
    for version,n,blocks in [("check20-v2",480,28),("check10-single-v2",60,7)]:
        root=DS/SYN/version
        proof=evidence(root/"verified.json")
        splits=proof["splits"]
        require(proof["passed"] and proof["kind"]==SYN and proof["version"]==version and
                sum(x["frames"] for x in splits)==sum(x["video_frames"] for x in splits)==n and
                sum(len(x["keyframes_and_valid_horizon"]) for x in splits)==blocks and
                all(x["rgb_mae_max"]<3.22 for x in splits),"DATASET_CHECK")
        for name,h in proof["hashes"].items():
            known(inside(root/name,root),h)
        results[version]=dict(frames=n,blocks=blocks,splits={x["split"]:x["episodes"] for x in splits})
    for case in ("check20-v1","check10-single"):
        path=DS/SYN/case/"REJECTED.json"
        require(path.is_file(),"MISSING_REJECTION")
        FILES.add(path)
    return dict(kind=SYN,version=env["lerobot"],source_checked=env["source"],results=results,real_ready=0)


def visual():
    replay=OUT/"replay"
    rrd={}
    for p in sorted(replay.glob("*.rrd")):
        parent=evidence(p.with_suffix(".json"))
        proof=evidence(p.with_suffix(".readback.json"))
        counts=proof["counts"]
        require(proof["verified"] and proof["sha256"]==parent["sha256"] and parent["rrd_verify"] and
                parent["frames"]==counts["/camera/front"] and all(
                counts["/joints/"+j+"/state"]==parent["states"] and
                counts.get("/joints/"+j+"/action",0)==parent["actions"] for j in JOINTS),"RRD_COUNTS")
        known(p,proof["sha256"])
        rrd[p.stem]=parent["frames"]
    require(sorted(rrd.values())==[60,120,1879,10382],"RRD_SET")
    mp4=replay/"phone-3fImHJ4k-full.mp4"
    movie=evidence(mp4.with_suffix(".json"))
    web=evidence(mp4.with_suffix(".webm.json"))
    require(movie["media_frames"]==web["media_frames"]==10613 and len(movie["gap_slates"])==231
            and movie["timestamps_readback"] and web["pts_max_error_s"]<.00051,"MOVIE")
    known(mp4,movie["sha256"])
    known(mp4.with_suffix(".webm"),web["sha256"])
    tb=evidence(OUT/"tensorboard.json")
    require(tb["kind"]==SYN and tb["service_stopped"] and tb["loopback_http_status"]==200 and
            len(tb["tags"])==9 and all(v==[0,10,20] for v in tb["tags"].values()),"TENSORBOARD")
    examples=evidence(MOCK/"comparison-test.json")
    require(len(examples["samples"])==5,"SAMPLE_COUNT")
    for sample in examples["samples"]:
        doc=read(MOCK/"comparison"/(sample+".json"))
        require(validate(doc) and doc["source"]==SYN and [x["step"] for x in doc["checkpoints"]]==[0,10,20],
                "COMPARISON")
        require(evidence(MOCK/"lineage/comparison"/(sample+".json"))["source"]==SYN,"COMPARISON_LINEAGE")
    return dict(rrd=rrd,preview_frames=10613,gap_cards=231,synthetic_tensorboard_tags=9,
                comparison_examples=5,real_trained_comparisons=0)

def diagnostics():
    current=evidence(OUT/"readiness.json")
    require(current["training_started"] is False and not current["ready_candidates"] and
            len(current["missing"])==5 and current["missing_bytes"]==906716332, "TRAIN_STATUS")
    summary=evidence(OUT/"trace/summary.json")
    require(summary["weight_sha256"]=="ae2d7b480e9ee6b2b174c9ac7f9fc8dd91f32e55221e0be97a01a56fa812f3d6"
            and len(summary["sample_ids"])==5 and summary["dispatch_ms"]=="NOT_SENT","TRACE_ROUTE")
    for name in summary["sample_ids"]:
        row=evidence(OUT/"trace"/(name+".json"))
        require(row["task"]==TASK and row["sample_id"]==name and row["output_shape"]==[1,50,6]
                and row["dispatch"]=="NOT_SENT" and row["checks"]["decision"]=="REJECT_LOCKED"
                and not row["checks"]["clipped"] and row["source"]=="OFFLINE_PREDICTION"
                and len(row["dataset_chunk"])==50 and all(len(q)==6 and all(map(math.isfinite,q))
                for q in row["dataset_chunk"]),"TRACE_LOCK")
    prechecks=[]
    for filename in ["preflight.json","preflight-fp32.json"]:
        doc=evidence(OUT/filename)
        require(doc["kind"]==SYN and doc["step"]==doc["probe_max_abs_delta"]==0 and
                doc["rng_restored"] and not doc["train_ready"] and doc["optimizer_state"]=="empty, zero updates",
                "PRECHECK")
        run=inside(doc["run"],PROJECT/"runs"/SYN)
        pointer=read(run/"last.json")
        folder=inside(run/pointer["checkpoint"],run)
        require(pointer["step"]==0 and pointer["hashes_sha256"]==doc["checkpoint_sha256"],"CHECKPOINT_LINK")
        known(folder/"hashes.json",doc["checkpoint_sha256"])
        for key,h in read(folder/"hashes.json").items():
            known(inside(folder/key,folder),h)
        files_below(run,"*.json")
        prechecks.append(dict(file=filename,step=0,probe_max_abs_delta=doc["probe_max_abs_delta"],rng_restored=True))
    return dict(blockers=current["blockers"],base_missing_bytes=current["missing_bytes"],
         weight_sha256=summary["weight_sha256"],historical_samples=summary["sample_ids"],
         end_to_end_ms=summary["latency_ms"]["end_to_end_ms"],nominal_seconds=summary["nominal_budget_s"],
         training_started=False,prechecks=prechecks,vram_peak="UNMEASURED",autonomous_trials=0)


class LinkList(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs=[]
        self.payload=None
        self.reading=False

    def handle_starttag(self,tag,attrs):
        self.reading=tag=="script" and dict(attrs).get("id")=="payload"
        for name,value in attrs:
            if name in ("href","src") and value:
                self.refs.append(value)

    def handle_endtag(self,tag):
        if tag=="script":
            self.reading=False

    def handle_data(self,data):
        if self.reading:
            self.payload=json.loads(data)


def links(pending=False):
    paths=set()
    for page in ["index","操作卡","运行说明","采集协议","验收报告"]:
        parser=LinkList()
        path=OUT/(page+".html")
        parser.feed(path.read_text())
        if page=="index":
            d=parser.payload
            require(d["serving"] is False and d["run"] is None and len(d["traces"])==len(d["demos"])==5,
                    "STATIC_VIEW")
            parser.refs.extend(d["links"].values())
            parser.refs.extend(d["video"][k] for k in ["mp4","webm","clip","keys_mp4","keys_webm"])
            parser.refs.extend(t[k] for t in d["traces"] for k in ["log","archive","processed"])
            parser.refs.extend(item["file"] for item in d["demos"])
        for ref in parser.refs:
            url=urlsplit(ref)
            if url.scheme=="https":
                continue
            require(not url.scheme and not url.netloc,"UNEXPECTED_LINK")
            item=inside(OUT/unquote(url.path),BASE) if url.path else path
            if pending and item in (ACCEPT,SUMS):
                continue
            require(item.is_file() and item.stat().st_size>0, "MISSING_LINK "+str(item))
            if item not in (ACCEPT,SUMS):
                paths.add(item)
    return paths


def check_history():
    entries=read(MANIFEST/"index-updates.json")["entries"]
    require(len(entries)==3, "RECORD_COUNT")
    for entry in entries:
        p=(VLA/entry["path"]).resolve()
        require(p.is_relative_to(VLA),"INVALID_RECORD")
        b=p.read_bytes()
        a=entry["offset"]
        z=a+entry["added_bytes"]
        require(digest(b[a:z])==entry["added_sha256"] and digest(b[:a]+b[z:])==entry["original_sha256"]
                and digest(b)==entry["updated_sha256"], "HISTORICAL_TEXT_CHANGED")
    return [e["path"] for e in entries]


def stopped_ports():
    logs=[OUT/"capture-test.log",SYN_RUN/"tensorboard-service.log"]
    logs.extend(sorted(OUT.parent.glob("capture-browser-00[2-9]/capture-test.log")))
    ports=set()
    for path in logs:
        ports.update(int(p) for p in re.findall(r"http://127\.0\.0\.1:(\d+)",path.read_text()))
    require(len(ports)>=2, "LOOPBACK_LOGS")
    for file in (Path("/proc/net/tcp"),Path("/proc/net/tcp6")):
        if file.is_file():
            for line in file.read_text().splitlines()[1:]:
                items=line.split()
                if items[3]=="0A":
                    require(int(items[1].split(":")[-1],16) not in ports, "TEST_PORT_STILL_LISTENING")
    return dict(source="WSL /proc/net/tcp tcp6",logged_loopback_ports=sorted(ports),listeners=0)


def code_proof():
    files=sorted(f for f in HERE.iterdir() if f.is_file() and f.suffix in
                 {".md",".py",".json",".sh",".txt",".html",".css",".cjs",".js"})
    require((HERE/"README.md").read_bytes()==(OUT/"运行说明.md").read_bytes(),"README")
    for file in files:
        if file.suffix==".py":
            tree=ast.parse(file.read_text())
            compile(tree,str(file),"exec")
            for node in ast.walk(tree):
                if isinstance(node,ast.Call):
                    name=getattr(node.func,"attr",None) or getattr(node.func,"id",None)
                    require(name not in ("send_action","VideoCapture","Serial","push_to_hub"),"FORBIDDEN_CALL")
        elif file.suffix in (".js",".cjs"):
            subprocess.run(["node","--check",file],check=True)
        elif file.suffix==".sh":
            subprocess.run(["bash","-n",file],check=True)
    # 校验清单作用于本次代码快照，后续编辑工作树不影响历史证据。
    bundle=MANIFEST/"offline_prep.zip"
    temp=MANIFEST/(uuid4().hex+".zip.tmp")
    with ZipFile(temp,"x",compression=ZIP_DEFLATED) as z:
        for file in files:
            z.write(file,"offline_prep/"+file.name)
    with ZipFile(temp) as z:
        require(z.testzip() is None and all(z.read("offline_prep/"+f.name)==f.read_bytes() for f in files),
                "SOURCE_ARCHIVE")
    temp.replace(bundle)
    FILES.add(bundle)
    return dict(archive=bundle.name,files={p.name:sha(p) for p in files},syntax_checked=True,
                forbidden_direct_calls=0)


def assemble():
    require(RUN=="prep-20261217T101359Z","THIS_SEAL_IS_RELEASE_SPECIFIC")
    archive.verify()
    storage=read(MANIFEST/"storage.json")
    require(storage["drive"]=="F" and storage["path"]==str(PROJECT) and storage["symlink"]
            and storage["atomic_json_verified"],"STORAGE")
    report=dict(id=ID,run_id=RUN,mode="OFFLINE_PREP",**LOCK,weight_updates=0,training_authorized=False,
                originals=read(PROJECT/"docs/originals.json"),history=history(),tests=software(),
                lerobot=dataset(),visual=visual(),diagnostics=diagnostics(),indices=check_history(),
                services=stopped_ports(),next_step="现场复验与单向真实目标通道核验，另行授权 CAPTURE 一条")
    html_links=links(pending=True)
    FILES.update(html_links)
    report["local_link_targets"]=len(html_links)+2
    report["source"]=code_proof()
    files_below(PROJECT/"docs")
    for glob in ("*.html","*.md","*.png","*.json","quarantine/*.json","replay/*.log","trace/*.png",
                 "SYNTHETIC_TEST/comparison/*.json"):
        files_below(OUT,glob)
    for glob in ("*.json","*.png","playwright.log","capture-test.log"):
        files_below(CAP,glob)
    files_below(BUDGET,"**/*.json")
    files_below(SYN_RUN,"metrics.jsonl")
    files_below(SYN_RUN,"tensorboard/events.out.tfevents.*")
    for name in ["environment.json","storage.json","requirements.lock","lerobot-train-help.txt","index-updates.json",
                 "convert-single-v2.log","convert-v2.log","precheck.log","precheck-fp32.log","ui-final2.log"]:
        FILES.add(MANIFEST/name)
    output=[]
    for file in sorted(FILES):
        require(file==inside(file,BASE) and file.is_file() and "\n" not in str(file) and "\\" not in str(file), str(file))
        h=KNOWN.get(file) or sha(file)
        output.append(f"{h}  {file}\n")
    report.update(manifest_entries=len(output)+1,remaining_bytes=shutil.disk_usage(PROJECT).free,
                  created_utc=datetime.now(timezone.utc).isoformat(),result="OFFLINE_PREP_EVIDENCE_ACCEPTED")
    write(ACCEPT,report)
    output.append(f"{sha(ACCEPT)}  {ACCEPT}\n")
    tmp=MANIFEST/(uuid4().hex+".tmp")
    with tmp.open("x",encoding="utf-8") as fp:
        fp.writelines(output)
        fp.flush()
        os.fsync(fp.fileno())
    require(not SUMS.exists(),"ALREADY_SEALED")
    tmp.rename(SUMS)
    print("首次编目",ACCEPT,report["local_link_targets"],report["remaining_bytes"],flush=True)


if __name__=="__main__":
    if not SUMS.is_file():
        assemble()
    subprocess.run(["sha256sum","--check","--strict","--quiet",SUMS],check=True)
    doc=read(ACCEPT)
    require(len(links())+2==doc["local_link_targets"],"LINK_DRIFT")
    print("校验通过",SUMS,doc["manifest_entries"],sha(SUMS))
