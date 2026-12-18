"""只读回放已关闭的本轮档案。分开标记采集结束、实际达标和未发送的时段。"""
from experiment import *
import pair,evidence
from livefix import viewer

OUT=SITE/"analysis-001"

def slots(log,frames):
    table=pair.slots(log,frames)
    skipped={r["slot"] for r in log["skipped"]}
    for s in table:
        if s["slot"] in skipped:
            require(s["request_index"] is None and s["state"] is None,"SKIP_MISMATCH")
            s["status"]="NOT_SENT"
    return table

def replay(*args):
    page=viewer(*args).decode()
    page=page.replace('const noData={','const noData={NOT_SENT:"未发送 · 调度跳过",')
    page=page.replace('实测记录 · 离线回看','实测记录 · 只读回看')
    page=page.replace('静态观测。按同一时段内的图像到达时刻减去完整应答读回时刻计算。无逐轴采样和曝光时间。缺失数据留空。',
      '仅供静态观测。灰色缺口保留原图，未发送时清空关节和姿态。时差取主机收到图像与读完应答之差，曝光和逐轴采样时间未知。')
    return page.encode()

describe_previous=evidence.describe
def stats(log,frames,table):
    result=describe_previous(log,frames,table)
    result.update(rx07_window_finished=log["rx07_complete"],skipped_count=len(log["skipped"]),
        rx07_target_passed=bool(log["rx07_complete"] and result["burst_valid"]==100 and not log["reason"]),
        rx08_full_10hz_passed=bool(result["pairs"]["50"]==100 and not log["reason"]),
        response_count_hz=result["burst_valid"]*1000/result["duration_ms"] if result["duration_ms"] else None,
        rx_raw_bytes=log.get("raw_size"),sha256=sha(DATA/"receiver.json"))
    return result

def export():
    proof=read(SESSION/"finished.json")
    require(proof["closed"] and proof["receiver_sha256"]==sha(DATA/"receiver.json") and
            sha(DATA/"receiver.json")==sha(SESSION/"handle.json") and os.name!="nt","CLOSED_ARCHIVE")
    pair.ID=evidence.ID=ID
    evidence.slots=slots
    evidence.replay=replay
    evidence.describe=stats
    OUT.mkdir()
    s,table,log=evidence.derived(DATA,OUT)
    print({k:v for k,v in s.items() if k in ("burst_sent","burst_valid","rx_hz","sample_hz","pairs","gap_ms","latency_ms")})

if __name__=="__main__":export()
