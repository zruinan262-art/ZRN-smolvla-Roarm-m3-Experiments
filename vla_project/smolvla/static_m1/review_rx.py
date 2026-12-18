"""仅在 WSL 读回 M1 的已归档日志。无设备调用，不把无启动字串当作未复位。"""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path("/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static")
CAM = ROOT / "static-20261217T123105Z"
SITES = [ROOT / "rx-20261217T130004Z", ROOT / "rx-20261217T130639Z"]
TASK = "M3S-SMOL-TRAIN-002.7-M1"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(value, error):
    if not value:
        raise ValueError(error)


def stamp(text):
    return datetime.fromisoformat(text)


def verify(row, step, run):
    check(row["step"] == step and row["id"] == run, "run_id")
    check(row["access"] == "GENERIC_READ" and row["application_tx_bytes"] == 0
          and not row["training_eligible"] and row["action_adapter"] == "LOCKED"
          and row["target_hz"] == 10 and row["robot_hz"] is None, "scope")
    check(row["before_open_rx"] is None and row["after_close_rx"] is None, "window")
    a = row["rx"]
    pairs = a["read_ms_bytes"]
    check(all(t >= 0 and n > 0 for t, n in pairs) and pairs == sorted(pairs, key=lambda x:x[0])
          and sum(n for t,n in pairs) == a["n_bytes"], "timing")
    check(a["hardware_loss"] is None and a["physical_pin_levels"] is None, "physical")
    check(row["opened"] or not (row["closed"] or row["port_states"] or a["n_bytes"]), "handle")
    if not pairs:
        check(a["sha256"] == sha256(b"").hexdigest(), "empty_hash")
    if row["opened"]:
        snap = row["before"]
        check(snap["com"] == "COM4" and snap["instance_match"] and snap["driver"] == "silabser"
              and all(snap["audit"]["checks"].values()), "pnp_before")
    facts = dict(step=step, opened=row["opened"], closed=row["closed"], rx_bytes=a["n_bytes"],
                 application_tx_bytes=0, lines=a["n_lines"], boot_seen=a["boot_signature"] if pairs else None,
                 reset_by_open=None, pin_transients=None, faults=row["faults"], full_window=row["full_window"],
                 serial_alerts=row["serial_alerts"], servo_failures=a["servo_fail"],
                 t1051_unverified=a["counts"].get("t1051_unverified",0), driver_delta=row.get("driver_delta"))
    if row["closed"]:
        check(stamp(row["closed_utc"]) >= stamp(row["opened_utc"])
              and row["closed_ms"] >= row["close_start_ms"] >= row["open_ms"], "close_time")
        facts.update(open_utc=row["opened_utc"], close_utc=row["closed_utc"],
                     handle_ms=round(row["closed_ms"]-row["open_ms"],3))
    if row["full_window"]:
        states = row["port_states"]
        check([x["t"] for x in states] == ["open", "receive", "before_close"], "phases")
        d = states[1]["dcb"]
        check(d["baud"]==115200 and d["bits"]==8 and d["stop_code"]==d["parity"]==0
              and not (d["software_flow"] or d["cts_dsr_flow"]), "format")
        check(d==states[2]["dcb"]==dict(states[0]["dcb"],baud=115200)
              and states[0]["lines"]==states[1]["lines"]==states[2]["lines"], "control_lines")
        window = round(row["receive_end_ms"]-row["receive_start_ms"],3)
        check(window>=9999.99 and (not pairs or (pairs[0][0]>=row["receive_start_ms"]
              and pairs[-1][0]<=row["receive_end_ms"])), "rx_window")
        if not row["faults"]:
            check(row["closed"] and all(row["after"]["audit"]["checks"].values()),"pnp_after")
        facts.update(window_ms=window, initial_baud=states[0]["dcb"]["baud"], baud=d["baud"],
                     dtr_mode=d["dtr_mode"], rts_mode=d["rts_mode"], driver_lines=states[1]["lines"],
                     polls=row.get("line_polls",0), max_read_gap_ms=a["longest_interblock_ms"],
                     rx_first_ms=a["first_ms"], rx_last_ms=a["last_ms"])
    if row["faults"]:
        result = "STOPPED"
    elif not pairs:
        result = "SILENT_WINDOW"
    elif a["n_lines"] == 0:
        result = "NO_COMPLETE_LINE"
    else:
        result = "RECEIVED"
    facts["result"] = result
    return facts


def audit(site):
    files = site / "observations"
    for line in (site/"checks/program.sha256").read_text().splitlines():
        expected, name = line.split("  ")
        check(digest(site/name)==expected, "hash_" + name)
    first = load(files/"started.json")
    last = load(files/"finished.json")
    check(first["source_sha256"] == digest(site/"windows/windows_rx.py")
          and first["id"]==last["id"] and first["local_start"] and not last["next_phase"], "source")
    rows = [load(files/"open.json")]
    if (files/"reopen.json").exists():
        rows.append(load(files/"reopen.json"))
    facts=[verify(row,i+1,last["id"]) for i,row in enumerate(rows)]
    if len(rows)==2:
        check(rows[0]["closed"] and rows[0]["full_window"] and not rows[0]["faults"]
              and not rows[0]["rx"]["boot_signature"] and
              stamp(rows[1]["utc"])>=stamp(rows[0]["finished_utc"]), "unexpected_reconnect")
    check(stamp(first["utc"])<=stamp(rows[0]["utc"])<=stamp(rows[-1]["finished_utc"])<=stamp(last["utc"]),
          "chronology")
    status="STOPPED" if rows[-1]["faults"] else ("CLOSED_TWICE" if len(rows)==2 else "CLOSED_ONCE")
    check(status==last["status"],"status")
    return dict(id=last["id"], status=status, sessions=facts,
                observation_hashes={p.name:digest(p) for p in sorted(files.glob("*.json"))})


def main():
    target=load(SITES[-1]/"windows/phase1.json")
    check(target==load(Path(__file__).with_name("phase1.json")), "target")
    camera=[]
    for folder in ("win-as30ef9s","win-u098kiam"):
        doc=load(CAM/"report"/folder/"acceptance.json")
        test=next(t for t in doc["tests"] if t["requested_hz"]==target["target_hz"])
        check(test["verified"] and test["readback"]==test["received"]==test["slot_count"]==50
              and not test["paired"] and not test["joint_samples"], "camera")
        camera.append(dict(run=folder,hz=10,frame_count=50,paired=0))
    runs=[audit(site) for site in SITES]
    sessions=[t for run in runs for t in run["sessions"]]
    summary=dict(project=TASK, phase1=target, previous_camera_only=camera, runs=runs,
                 opened=sum(s["opened"] for s in sessions), closed=sum(s["closed"] for s in sessions),
                 received_bytes=sum(s["rx_bytes"] for s in sessions), application_tx_bytes=0,
                 next_phase=False, real_feedback_rate_hz=None, verified_six_axis_samples=0)
    print(json.dumps(summary,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
