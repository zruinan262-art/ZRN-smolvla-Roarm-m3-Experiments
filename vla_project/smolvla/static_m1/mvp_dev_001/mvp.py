"""仅离线复用已验证的 M1 接收与调度。不导入实机启动入口。"""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"rx06_fix_001"))
from experiment import BASE,SESSION,DATA,MS,read,put,sha
import joint,pair,evidence,schedule_candidate,test_schedule

COUNT,PERIOD=25,200*MS

def measure(start,requests,frames):
    # 以原始单调时间为基准。每槽最多一组，不跨槽借样本，多余记录仍保留。
    for items,key,stamp in ((requests,"index","rx_ns"),(frames,"seq","camera_ns")):
        if len({x[key] for x in items})!=len(items) or any(a[stamp]>=b[stamp] for a,b in zip(items,items[1:])):
            raise ValueError("重复或乱序")
    if any(not r["valid"] or r["tx_ns"]>r["rx_ns"] for r in requests):
        raise ValueError("无效应答")
    slots=[]
    for i in range(COUNT):
        lo=start+i*PERIOD
        rs=[r for r in requests if lo<=r["rx_ns"]<lo+PERIOD]
        fs=[f for f in frames if lo<=f["camera_ns"]<lo+PERIOD]
        match=next(((r,f) for r in rs for f in fs if lo<=r["tx_ns"] and
                    0<=f["camera_ns"]-r["rx_ns"]<=100*MS),None)
        slots.append(dict(slot=i,start_ns=lo,received=[r["index"] for r in rs],
            pair=None if not match else dict(index=match[0]["index"],tx_ns=match[0]["tx_ns"],
                rx_ns=match[0]["rx_ns"],seq=match[1]["seq"],camera_ns=match[1]["camera_ns"],
                gap_ms=(match[1]["camera_ns"]-match[0]["rx_ns"])/MS)))
    ts=[r["rx_ns"] for r in requests if start<=r["rx_ns"]<start+COUNT*PERIOD]
    matched=sum(s["pair"] is not None for s in slots)
    return dict(samples=len(ts),matched=matched,pct=100*matched/COUNT,
        empty=[s["slot"] for s in slots if not s["received"]],
        interval_ms=evidence.distribution([(b-a)/MS for a,b in zip(ts,ts[1:])]),slots=slots)

def simulate():
    # 在独立模拟进程中变更现有时间格；不修改历史代码、设备权限或安全阈值。
    for module in (joint,pair,evidence,schedule_candidate):
        module.COUNT,module.PERIOD=COUNT,PERIOD
    describe=evidence.describe
    def collect(log,frames,table):
        assert log["rx07_complete"] and not log["serial_errors"] and not log["reason"]
        assert log["stop_ns"]-log["start_ns"]==5_000*MS and log["accepted"]==26
        result=measure(log["start_ns"],log["requests"][1:],frames)
        assert not result["empty"] and result["matched"]>=23
        sim.update(result)
        # 旧演练默认按 100 ms 计算抖动，5 Hz 时按 200 ms 重算。
        stats=describe(log,frames,table)
        times=[r["rx_ns"] for r in log["requests"][1:]]
        sim["abs_jitter_ms"]=stats["abs_jitter_ms"]=evidence.distribution(
            [abs(b-a-PERIOD)/MS for a,b in zip(times,times[1:])])
        return stats
    sim=dict(kind="SYNTHETIC_TEST",opens_real=0)
    evidence.describe=collect
    sim["hz"]=test_schedule.simulate(test_schedule.Candidate)["rx_hz"]
    return sim

if __name__=="__main__":
    assert os.name!="nt" and __debug__
    a=read(SESSION/"handle.json")
    assert a["closed"] and not a["serial_errors"] and not a["reason"]
    assert sha(SESSION/"handle.json")==read(SESSION/"finished.json")["receiver_sha256"]
    history=[measure(a["start_ns"]+i*5000*MS,a["requests"][1:],read(DATA/"camera.json")) for i in range(2)]
    out=BASE/"MVP-DEV-001"
    out.mkdir()
    put(out/"history.json",dict(source=a["id"],windows=history,diagnostic_only=True))
    put(out/"simulation.json",simulate())
