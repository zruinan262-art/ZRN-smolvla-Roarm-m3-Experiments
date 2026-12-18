"""RX03 的独立回读，不导入设备实现。所有时间差都采用同一个单调时钟。"""
import json
from pathlib import Path
from review_rx import ROOT, verify, digest, load, check, stamp

ID = "M3S-SMOL-TRAIN-002.7-M1-RX03"
SITE = ROOT / "rx-20261217T142042Z"
HERE = Path(__file__).resolve().parent


def review():
    obs, checks = SITE/"observations", SITE/"checks"
    names = ("started", "preflight", "attempt", "open", "finished")
    check(set(p.name for p in obs.iterdir()) == {n+".json" for n in names}, "only_one_attempt")
    start, pre, attempt, row, end = (load(obs/(k+".json")) for k in names)
    file = checks/"onsite.json"
    auth = load(file)
    check(digest(file)==start["onsite_sha256"] and start["files"]==auth["files"], "scope_hash")
    check(all(digest(HERE/name)==sha for name,sha in start["files"].items()), "source_hash")
    check(digest(obs/"open.json")==end["open_sha256"], "receipt")
    check(all(i["id"]==ID for i in (auth,start,attempt,row,end)), "run_id")
    check(auth["open_limit"]==attempt["allowed_attempts"]==row["open_attempts"]==1
          and attempt["exclusive"] and not attempt["tx_allowed"] and not auth["reconnect"]
          and not row["reconnect_allowed"] and auth["tx_limit"]==row["arm_commands"]==0,
          "authorization")
    facts = verify(row, 1, ID)
    check(pre["port"]==row["before"] and row["opened"] and row["closed"]
          and row["successful_closes"]==1 and row["after"]["mapping"]==row["before"]["mapping"]
          and all(row["after"]["audit"]["checks"].values()), "port")
    times = [start["utc"], row["utc"], pre["utc"], attempt["utc"], row["opened_utc"],
             row["closed_utc"], row["after"]["utc"], row["finished_utc"], end["utc"]]
    check(times==sorted(times,key=stamp), "chronology")
    check(not row["full_window"] and end["status"]=="STOPPED" and not end["next_phase"]
          and len(row["serial_alerts"])==1 and not row["paired_samples"], "failed_window")
    a=row["serial_alerts"][0]
    check(a["errors"]==2 and a["decoded"]==["OVERRUN"] and a["tx_pending"]==0
          and a["rx_pending"]>0 and row["queue_at_open"]==dict(errors=0,rx_pending=0,tx_pending=0),
          "queue")
    check(row["open_ms"] <= row["receive_start_ms"] <= a["ms"] <= row["close_start_ms"]
          <= row["closed_ms"], "monotonic_order")
    first,active = row["port_states"]
    d=active["dcb"]
    check(d==first["dcb"] and (d["baud"],d["bits"],d["parity"],d["stop_code"])==(115200,8,0,0)
          and not row["baud_config_needed"] and first["lines"]==active["lines"], "dcb")
    check(not row["rows"] and not row["reported_t1051"] and not facts["rx_bytes"]
          and not row["block_times_ns"] and not row["rx"]["markers"], "no_payload")
    cam=[start["preview"],pre["preview"],load(checks/"camera-poll.json")["camera"],end["preview"]]
    check(all(c["pid"]==cam[0]["pid"] and c["stage"]=="PREVIEW"
              and c["roi"]==[560,4,1328,1055] and not c["encode_error"] for c in cam), "preview")
    check(all(b["display_acks"]>a["display_acks"] and b["read_seq"]>a["read_seq"]
              for a,b in zip(cam,cam[1:])), "refresh")
    facts.update(id=ID, result="STOPPED_CE_OVERRUN", ten_second_pass=False, authorized_seconds=10,
                 open_attempts=row["open_attempts"], closes=row["successful_closes"], read_calls=row["reads"],
                 active_dcb=d, sampled_lines=active["lines"], extra_line_polls=row.get("line_polls",0),
                 rx_to_alert_ms=round(a["ms"]-row["receive_start_ms"],3),
                 open_to_alert_ms=round(a["ms"]-row["open_ms"],3),
                 alert_to_close_ms=round(row["closed_ms"]-a["ms"],3),
                 rx_queued_unread=a["rx_pending"], lost_byte_count=None,
                 startup_log_decodable=False, reset=None, servo_health=None,
                 overcurrent=None, overtemperature=None, supply_voltage=None, torque=None,
                 driver_tx_delta=None, arm_commands=0, verified_joint_samples=0, feedback_rate_hz=None,
                 paired=0, training_eligible=False, next_authorization_required=True,
                 pause="AFTER_RX03_CLOSED_NO_REOPEN", preview_snapshots=cam,
                 hashes={p.name:digest(p) for p in sorted(obs.glob("*.json"))})
    return facts


if __name__=="__main__":
    data = (json.dumps(review(),indent=2,ensure_ascii=False)+"\n").encode()
    path = SITE/"checks/readback.json"
    if path.exists():
        check(path.read_bytes()==data,"archive_changed")
    else:
        with path.open("xb") as f:
            f.write(data)
    print(data.decode())
