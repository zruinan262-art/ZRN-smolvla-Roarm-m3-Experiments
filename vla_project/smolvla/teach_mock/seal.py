"""002 交付检查。对已封存版本只读验签，记录台后续新回合不会进入本次历史批次。"""
from __future__ import annotations
from m2 import *
import ast
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import sys
import subprocess
from zipfile import ZipFile,ZIP_DEFLATED

ACCEPT=M/"acceptance.json"
HASHES=M/"SHA256SUMS.txt"
ZIP=M/"teach_mock.zip"
ART=set()


def pinned(path):
    check(path.is_file() and not path.is_symlink() and inside(path,P)==path,"INVALID_OUTPUT "+str(path))
    ART.add(path)
    return path


def data(name):
    d=read(pinned(OUT/name))
    check(all(d[k]==v for k,v in LOCK.items()) and d.get("kind",K)==K and not d.get("weight_updates",0)
          and not d.get("ready",False) and not d.get("training_eligible",False),"DOMAIN "+name)
    return d


def bind(folder):
    for path in folder.rglob("*"):
        if path.is_file() and not any(x.startswith(".") or x=="cache" for x in path.relative_to(folder).parts):
            pinned(path)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths=set()

    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k not in ("src","href") or not v:
                continue
            link=urlsplit(v)
            if link.scheme in ("https","http","data"):
                check(tag=="a" or link.scheme=="data","EXTERNAL_MEDIA")
                continue
            if link.path:
                p=(OUT/unquote(link.path)).resolve()
                check((p.is_relative_to(OUT) or p==LEGACY/"index.html") and p.is_file(),"MISSING_LINK "+str(p))
                self.paths.add(p)


def snapshot():
    # 只归档 002 源码。001 对照上一轮已签名的清单，绝不运行以前的训练和采集入口。
    previous=read(OLD/"manifests"/OLD_RUN/"acceptance.json")["source"]["files"]
    check(all(sha(ROOT/"smolvla/offline_prep"/p)==h for p,h in previous.items()),"SOURCE_001_CHANGED")
    source={p.name:sha(p) for p in sorted(SOURCE.iterdir()) if p.is_file() and p.suffix in
            (".cjs",".js",".py",".sh",".md",".html",".cpp",".json")}
    for name in source:
        file=SOURCE/name
        if file.suffix==".py":
            tree=ast.parse(file.read_text())
            compile(tree,str(file),"exec")
            for node in ast.walk(tree):
                if isinstance(node,ast.Call):
                    func=getattr(node.func,"attr",None) or getattr(node.func,"id",None)
                    check(func not in ("Serial","VideoCapture","push_to_hub","send_action","init_node","move_init","enable_torque"),
                          "REAL_IO_REFERENCE")
        if file.suffix in (".js",".cjs"):
            subprocess.run(["node","--check",str(file)],check=True)
        if file.suffix==".sh":
            subprocess.run(["bash","-n",str(file)],check=True)
    if not ZIP.exists():
        temp=ZIP.with_suffix(".tmp")
        with ZipFile(temp,"x",compression=ZIP_DEFLATED) as z:
            for name in source:
                z.write(SOURCE/name,"teach_mock/"+name)
        temp.rename(ZIP)
    with ZipFile(pinned(ZIP)) as z:
        check(not z.testzip() and len(z.namelist())==len(source) and
              all(digest(z.read("teach_mock/"+k))==v for k,v in source.items()),"CODE_SNAPSHOT")
    return dict(archive=str(ZIP.relative_to(P)),files=source,prior_files_unchanged=len(previous))


def validate():
    sdk=data("sdk.json")
    operation=data("operation.json")
    check(sdk["lock"]["commit"]==operation["pin"] and not sdk["constructor_called"] and
          not operation["official_demo_executed"] and not sdk["automatic_replay_allowed"],"SDK_MODE")
    doc=pinned(P/"docs/sdk-m3-reference.zip")
    check(sha(doc)==operation["source_zip_sha256"],"DOC_ARCHIVE")
    with ZipFile(doc) as z:
        check(not z.testzip() and len(z.namelist())==13,"UPSTREAM_SNAPSHOT")
        for name,h in sdk["source_sha256"].items():
            check(digest(z.read(name+(".txt" if name.endswith(".py") else "")))==h,"SDK_SOURCE")
    check(data("gravity.json")["hardware_load_rating"] is None and data("motion-review.json")["replay_allowed"] is False,
          "NO_REAL_APPROVAL")
    check(data("serial.json")["fresh_proven"]==0 and not data("pty-async.json")["physical_port_opened"],"SERIAL_REAL")
    for name,prefix in (("pty.json","pty-rx-"),("pty-async.json","pty-async-")):
        runs=data(name)["benchmarks"]
        check([x["fps_requested"] for x in runs]==[20,10],"RATE_ORDER")
        for test in runs:
            base=RAW/(prefix+str(test["fps_requested"]))
            check(test["manifest"]==sha(base/"COMMITTED.json") and test["original_stream_sha256"]==sha(base/"response.bin")
                 and test["fresh_axes_proven"]==test["host_to_device_requests"]==test["expected_packets_missing"]==0 and
                 test["source_bytes_identical"],"PTY_BENCH")
    tests=data("tests.json")
    extra=data("followup.json")
    ui=data("ui-test.json")
    check(tests["passed"] and extra["passed"] and not tests["skipped"] and ui["ok"] and not ui["unexpected"]
          and not ui["errors"] and ui["loopback_closed"] and read(OUT/"reopen.json")["reopened_after_restart"],"TESTS")
    drag=data("drag.json")
    check(drag["action_label"]=="ACTION_LABEL_UNAVAILABLE" and drag["actual_targets"]==0 and
          drag["paired_frames"]==drag["sdk_export"]["records"]==526 and drag["observation_check"]=="PASS_SYNTHETIC_ONLY",
          "DRAG_MANIFEST")
    check([x["outcome"] for x in ui["episodes"]]==["FAILED","INTERRUPTED","FULL"] and
          ui["episodes"][-1]["frames"]==526,"UI_CASES")
    episodes={drag["episode"],*[item["episode"] for item in ui["episodes"]],*tests["test_episodes"]}
    # 只在此批次的小型模拟索引中补收首次测试留下的中断片段。
    for path in (P/"reports/drag").glob("drag-*.quality.json"):
        d=read(path)
        if d["kind"]==K and read(P/d["relative_path"]/"episode.json")["run"]==RUN:
            episodes.add(d["episode"])
    for id in episodes:
        folder=subpath(P/"raw"/K/"drag",id)
        idx=P/"reports/drag"
        result=read(pinned(idx/(id+".quality.json")))
        pinned(idx/(id+".json"))
        for prev in (idx/"recovery").glob(id+"-*.json"):
            pinned(prev)
        check(not result["eligible"] and all(result["counts"][k]==0 for k in
              ("computed","approved","mock_writes","real_writes","real_ack","real_feedback")) and
              sha(folder/"COMMITTED.json")==result["manifest_sha256"],"CONTAMINATED")
        check(all(sha(folder/k)==v for k,v in read(folder/"COMMITTED.json").items()),"RAW_DRIFT")
        if result["sdk_export"]:
            file=pinned(P/result["sdk_export"]["path"])
            check(sha(file)==result["sdk_export"]["sha256"],"SDK_FILE")
        bind(folder)
    for name,actions in [("demo",526),("drag",0),("shadow",526)]:
        md=data("replay/"+name+".json")
        rd=data("replay/"+name+".readback.json")
        check(md["frames"]==md["states"]==526 and md["actions"]==actions and md["rrd_verify"] and rd["verified"]
              and md["sha256"]==rd["sha256"]==sha(OUT/"replay"/(name+".rrd")),"RRD")
    for filename in ("dataset.json","shadow.json"):
        d=data(filename)
        folder=subpath(P/"datasets"/K,d["version"])
        evidence=read(folder/"verified.json")
        check(d["verification_sha256"]==sha(folder/"verified.json") and evidence["passed"] and
              evidence["training_statistics"]=="TEST ONLY" and evidence["splits"][0]["frames"]==526 and
              not (folder/"REJECTED.json").exists() and not (folder/"READY.json").exists(),"BAD_DATASET")
        check(all(sha(folder/k)==v for k,v in evidence["hashes"].items()),"DATASET_HASH")
        bind(folder)
    for old in [FIRST_DS,P/"datasets"/K/(RUN+"-shadow-v1")]:
        if old.is_dir():
            check((old/"REJECTED.json").is_file() and not (old/"READY.json").exists(),"REJECTION")
            bind(old)
    shadow=data("shadow.json")
    check(shadow["phone_events"]==0 and shadow["origin"]=="MEMORY_ONLY" and
          shadow["reference_episode"]==drag["episode"] and shadow["simultaneous_feedback_diff_frames"]>0 and
          shadow["actual_device_transmissions"]==0 and data("proxy.json")["pseudo_labels_exported"]==0,"PROVENANCE")
    for folder in (EP,RAW/shadow["episode"]):
        check(all((folder/(name+".jsonl")).stat().st_size==0 for name in ("real_writes","real_ack","real_feedback")),
              "REAL_SEND")
    reader=Links()
    for page in ("index.html","验收报告.html"):
        reader.feed((OUT/page).read_text())
    check((OUT/"验收报告.md").read_bytes()==(SOURCE/"验收报告.md").read_bytes(),"REPORT_CHANGED")
    for folder in [OUT,RAW,M]:
        bind(folder)
    return dict(**FLAGS,id=ID,run=RUN,phase="OFFLINE_PREP",utc=utc(),result="OFFLINE_OBSERVATION_VERIFIED",
         firmware_on_device="NOT_VERIFIED",replay_allowed=False,official_rev=operation["pin"],
         original_capture=drag["episode"],quality_indices=sorted(episodes),source_pty="virtual pair only",
         source=snapshot(),unit_tests=tests["n"]+extra["n"],browser_groups=len(ui["checks"]),
         report_link_targets=len(reader.paths),real_training_episodes=0,ready=False,hardware_gate="BLOCKED",
         suspended=["PHONE_REMOTE_NEW_FEATURES","ACTIVE_GRAVITY_COMPENSATION","REAL_HW","TRAIN","CLOUD_GPU"],
         next="ONSITE_SUPPORT_AND_SAFE_STOP_REVIEW_FIRST",eligible=False)


def main():
    check(sys.argv[1:] in ([],["status"]),"ARGUMENT")
    if sys.argv[1:]:
        print(OUT/"index.html")
        if ACCEPT.exists() and HASHES.exists():
            doc=read(ACCEPT)
            print(doc["result"],doc["hardware_gate"],doc["real_feedback_hz"],doc["action_adapter"])
            print("manifest",doc["manifest_entries"],sha(HASHES))
        else:
            print("UNSEALED")
        return
    if not HASHES.exists():
        check(not ACCEPT.exists(),"INCOMPLETE_ACCEPTANCE")
        proof=validate()
        sums=[f"{sha(file)}  {file}\n" for file in sorted(ART)]
        proof.update(remaining_bytes=shutil.disk_usage(P).free,manifest_entries=len(sums)+1,
              listed_bytes=sum(f.stat().st_size for f in ART))
        fresh(ACCEPT,proof)
        sums.append(f"{sha(ACCEPT)}  {ACCEPT}\n")
        temp=M/(next_id("sums")+".tmp")
        temp.write_text("".join(sums))
        temp.rename(HASHES)
    subprocess.run(["sha256sum","--check","--strict","--quiet",str(HASHES)],check=True)
    print("VERIFIED",read(ACCEPT)["manifest_entries"],HASHES,sha(HASHES))

if __name__=="__main__":
    main()
