"""RX04 的 WSL 独立回读。仅验证归档和固定诊断行，不调用串口及 Windows 接口。"""
from pathlib import Path
from hashlib import sha256
import json
from review_rx import ROOT, check, load, digest, verify, stamp

HERE = Path(__file__).resolve().parent
SITE = ROOT/"rx-20261217T142711Z"
OLD = ROOT/"rx-20261217T142042Z"
ID = "M3S-SMOL-TRAIN-002.7-M1-RX04"
SRC = Path("/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example")


def put(path, data):
    if path.exists():
        check(path.read_bytes()==data,"SEALED_ARTIFACT_CHANGED")
    else:
        with path.open("xb") as f:
            f.write(data)


def main():
    obs, checks = SITE/"observations", SITE/"checks"
    names = ["started","preflight","attempt","open","finished"]
    check(set(p.name for p in obs.iterdir()) == {x+".json" for x in names}|{"passive.dpapi"},"FILES")
    start,pre,attempt,row,end = [load(obs/(n+".json")) for n in names]
    a = load(checks/"onsite.json")
    check(start["files"]==a["files"] and start["onsite_sha256"]==digest(checks/"onsite.json")
          and all(digest(HERE/k)==v for k,v in a["files"].items()),"SOURCES")
    check(end["open_sha256"]==digest(obs/"open.json")
          and a["previous_open_sha256"]==digest(OLD/"observations/open.json"),"CHAIN")
    check(all(x["id"]==ID for x in [a,start,attempt,row,end]),"ID")
    check(a["selected"]==1 and a["open_limit"]==row["open_attempts"]==row["successful_closes"]==1
          and row["closed"] and row["opened"] and attempt["exclusive"] and not attempt["tx_allowed"]
          and not a["reconnect"] and not row["reconnect_allowed"] and not row["next_phase"]
          and row["arm_commands"]==row["application_tx_bytes"]==0,"SCOPE")
    check(row["before"]==pre["port"] and row["before"]["mapping"]==row["after"]["mapping"]
          and all(row["after"]["audit"]["checks"].values()),"IDENTITY")
    facts = verify(row,1,ID)
    times = [start["utc"],row["utc"],pre["utc"],attempt["utc"],row["opened_utc"],row["closed_utc"],
             row["after"]["utc"],row["finished_utc"],end["utc"]]
    check(times==sorted(times,key=stamp),"ORDER")
    first,active = row["port_states"]
    d = active["dcb"]
    check(first["dcb"]==d and (d["baud"],d["bits"],d["parity"],d["stop_code"])==(115200,8,0,0)
          and first["lines"]==active["lines"] and not row["baud_config_needed"]
          and row["read_mode"]==[4294967295,0,0,0,0],"STATE")
    rx = row["rx"]
    check(not row["full_window"] and end["status"]=="STOPPED"
          and row["faults"]==["SERVO_COMM_FAILURE"] and row["feedback"]["reason"]==row["faults"][0]
          and not row["serial_alerts"] and row["fragment"] is None and row["fragment_request_ns"] is None,
          "STOP")
    check(rx["n_lines"]==1 and rx["tail"]==0 and rx["servo_fail"]=={"12":1}
          and rx["markers"]==[dict(ms=rx["first_ms"],mark="SERVO_FEEDBACK_FAILED",servo="12")]
          and rx["first_ms"]==rx["last_ms"] and not row["rows"] and not row["reported_t1051"]
          and not row["paired_samples"] and not row["feedback"]["messages"],"MESSAGE")
    # 使用样例源码的白名单字符串和 CRLF 重组唯一一整行，逐字节摘要相同才可出具文本。
    files = ["RoArm-M3_config.h","RoArm-M3_module.h","RoArm-M3_example.ino"]
    config, module, ino = [(SRC/f).read_text().splitlines() for f in files]
    check(config[86].split()==["#define","SHOULDER_DRIVING_SERVO_ID","12"]
          and 'Serial.print("Servo ID:")' in module[96] and 'Serial.println(" status: failed.")' in module[97]
          and "SHOULDER_DRIVING_SERVO_ID" in module[626] and "RoArmM3_getPosByServoFeedback()" in ino[201],
          "REFERENCE")
    allowed = b"Servo ID:12 status: failed.\r\n"
    seal = row["sealed"]["passive"]
    check(len(allowed)==rx["n_bytes"]==seal["bytes"]==29 and rx["read_ms_bytes"]==[[rx["first_ms"],29]]
          and sha256(allowed).hexdigest()==rx["sha256"]==seal["sha256"] and seal["roundtrip_verified"]
          and seal["sealed_sha256"]==digest(obs/"passive.dpapi") and seal["sealed_bytes"]==(obs/"passive.dpapi").stat().st_size,
          "PAYLOAD")
    check(row["receive_start_ms"]<=rx["first_ms"]<=row["close_start_ms"]<=row["closed_ms"],"RX_TIME")
    cams = [start["preview"], pre["preview"], end["preview"]]
    check(all(v["pid"]==cams[0]["pid"] and v["stage"]=="PREVIEW" and not v["encode_error"] and
              v["roi"]==[560,4,1328,1055] for v in cams)
          and all(a["display_acks"]<b["display_acks"] and a["read_seq"]<b["read_seq"]
                  for a,b in zip(cams,cams[1:])),"PREVIEW")
    facts.update(id=ID, result="STOPPED_SERVO_COMM_FAILURE", pause="AFTER_RX04_CLOSED_NO_REOPEN",
        requested_seconds=a["duration_s"], ten_second_pass=False, attempts=row["open_attempts"],
        closes=row["successful_closes"], read_calls=row["reads"], dcb=d, driver_lines=active["lines"],
        receive_to_marker_ms=round(rx["first_ms"]-row["receive_start_ms"],3),
        marker_to_close_ms=round(row["closed_ms"]-rx["first_ms"],3), verified_announcement=allowed.decode("ascii"),
        text_method="KNOWN_FIRMWARE_LINE_MATCHED_ENTIRE_PAYLOAD_SHA256", sealed=seal,
        application_commands=0, verified_joint_samples=0, voltage=None, current=None, temperature=None,
        torque=None, reset_confirmed=None, hardware_integrity=None, physical_cause=None, paired=0, training_eligible=False,
        reference_sha256={f:digest(SRC/f) for f in files}, observed_sha256={p.name:digest(p) for p in obs.iterdir()},
        preview=cams)
    put(checks/"servo-alert.txt",allowed)
    # 固定排序，独立回读时比较每个字段，禁止改写原始记录。
    put(checks/"readback.json",(json.dumps(facts,sort_keys=True,indent=2)+"\n").encode())
    print({k:facts[k] for k in ("result","attempts","closes","application_tx_bytes","rx_bytes","handle_ms",
                               "receive_to_marker_ms","marker_to_close_ms","verified_announcement")})


if __name__=="__main__":
    main()
