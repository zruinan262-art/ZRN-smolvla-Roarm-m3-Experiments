"""关口后离线导出，沿用原始时间槽和 100 ms 配对。"""
from session_mvp import *
import json,cv2
out=SITE/"analysis-001"
assert __debug__ and os.name!="nt"
log=read(SESSION/"handle.json")
assert log["closed"] and read(SESSION/"finished.json")["closed"]
assert sha(SESSION/"handle.json")==sha(DATA/"receiver.json")==read(SESSION/"finished.json")["receiver_sha256"]
assert log["attempts"]==log["closes"]==1 and log["write_calls"]<=26
assert (DATA/"tx.bin").read_bytes()==e.WIRE*log["completed_writes"]
assert not log["motion_commands"] and not log["torque_commands"]
describe=evidence.describe
def stats(a,frames,rows):
    s=describe(a,frames,rows)
    times=[r["rx_ns"] for r in a["requests"][1:] if r["valid"]]
    s["abs_jitter_ms"]=evidence.distribution([abs(y-x-200*MS)/MS for x,y in zip(times,times[1:])])
    n=sum(r["paired_index"] is not None for r in rows)
    s["pairs"]["100"]=n
    s["pct_planned"]["100"]=4*n if rows else None
    s["pct_captured"]["100"]=100*n/s["frames"] if s["frames"] else None
    return s
def viewer(*args):
    page=livefix.viewer(*args).decode()
    for x,y in [("RX06-FIX-001","MVP-FINAL-001"),("10 秒","5 秒"),("10 Hz","5 Hz"),
        (" / 101"," / 26"),(" / 100"," / 25"),("100 个计划时段","25 个计划时段"),
        ("repeat(100,","repeat(25,"),('max="99"','max="24"'),("0,99)","0,24)"),
        ("i<100;","i<25;"),("===99","===24"),(">=99",">=24"),("},100);","},200);"),
        ("*100/ticks","*25/ticks"),("d.gap/50","d.gap/100"),("OUTSIDE_50MS","OUTSIDE_100MS")]:
        page=page.replace(x,y)
    return page.encode()
evidence.describe=stats
evidence.replay=viewer
out.mkdir()
s,rows,_=evidence.derived(DATA,out)
print({k:s[k] for k in ('rx_hz','rx_intervals_ms','pairs','gap_ms','volts','latency_ms','abs_jitter_ms')})
