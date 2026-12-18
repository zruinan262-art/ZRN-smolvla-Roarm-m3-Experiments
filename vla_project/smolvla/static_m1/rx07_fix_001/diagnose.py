"""仅离线复核本次首包终止路径。故障片段不作为状态，不解封或补写尾字节。"""
from setup07 import *
import csv,cv2,json
assert __debug__ and os.name!="nt"
out=SITE/"analysis-001"
a=read(SESSION/"handle.json")
fin=read(SESSION/"finished.json")
assert sha(SESSION/"handle.json")==sha(DATA/"receiver.json")==fin["receiver_sha256"]
assert a["closed"] and fin["closed"] and a["attempts"]==a["closes"]==a["completed_writes"]==a["write_calls"]==1
assert a["motion_commands"]==a["torque_commands"]==a["accepted"]==0 and not a["training_eligible"]
assert (DATA/"tx.bin").read_bytes()==e.WIRE and a["start_ns"] is None and not a["rx06_pass"]
q,=a["requests"]
err,=a["serial_errors"]
assert err["errors"]==2 and err["decoded"]==["OVERRUN"] and a["reason"]=="COM_ERROR"
assert not q["valid"] and q["rx_ns"] is None and not (DATA/"T1051.jsonl").stat().st_size
assert not (out/"sync.jsonl").stat().st_size and not read(DATA/"camera.json")
row,=csv.DictReader((out/"joints.csv").open(encoding="utf-8-sig"))
assert row["valid"]=="False" and not row["volts"] and not row["J1_rad"]
p=read(DATA/"partial.json")
proof=read(DATA/"rx-proof.json")
assert proof["roundtrip_verified"] and sha(DATA/"rx.dpapi")==proof["sealed_sha256"]
assert p["raw_sha256"]==proof["sha256"]==a["raw_sha256"] and not p["valid"] and not p["lf"]
blocks=a["reader"]["blocks"]
n=0
for b in blocks:
    assert b["offset"]==n and b["rx_ns"]<err["mono_ns"]
    n+=b["size"]
assert n==a["raw_size"]==proof["bytes"]==321 and not blocks[-1]["delivered"]
assert sum(b["size"] for b in blocks if b["delivered"])==a["quarantine_offset"]==320
delta=a["driver"]["delta_at_close"]
assert delta["rx"]==n+err["rx_pending"]==323 and delta["tx"]==10
im=read(DATA/"rx06-probe.json")
jpg=DATA/"rx06-probe.jpg"
assert not im["paired"] and jpg.stat().st_size==im["n"]
image=cv2.imread(str(jpg))
assert image.shape==(1080,1920,3)
assert cv2.imwrite(str(out/"probe-roi.jpg"),image[4:1059,560:1888])
tx=q["tx_ns"]
def ms(t):return (t-tx)/1e6
events=[("独占打开 COM4",a["open_ns"]),("前置图像 · 无配对",im["camera_ns"]),("唯一查询 T105",tx),("写完 10 B",q["write_end_ns"])]
events+=[(f'读取 {b["size"]} B · '+("交给解析器" if b["delivered"] else "隔离"),b["rx_ns"]) for b in blocks]
events+=[("CE_OVERRUN · 停发",err["mono_ns"]),("COM4 已关闭",a["close_ns"])]
assert all(x[1]<=y[1] for x,y in zip(events,events[1:]))
rows=[dict(event=k,mono_ns=t,from_tx_ms=ms(t)) for k,t in events]
with (out/"events.csv").open("x",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
with (out/"events.jsonl").open("x") as f:
    for r in rows:print(json.dumps(r,ensure_ascii=False),file=f)
summary=dict(id=ID,kind=e.REAL,closed=True,training_eligible=False,driver_delta=delta,error=err,
    first_byte_ms=ms(q["first_byte_ns"]),fault_ms=ms(err["mono_ns"]),close_after_error_ms=(a["close_ns"]-err["mono_ns"])/1e6,
    rx_bytes=n,accepted=0,rx07_started=False,rx08_started=False,physical_sync_ms=None,probe_sha256=sha(jpg))
put(out/"independent.json",summary)
print(summary)
