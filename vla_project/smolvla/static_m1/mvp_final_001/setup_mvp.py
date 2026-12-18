"""复用原采集、调度与显示。本模块不创建任何设备，不提供实机入口。"""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"rx06_fix_001"))
import experiment as e
from experiment import require,put,MS
import joint,pair,evidence,port,schedule_candidate,runfix,livefix
SITE=e.BASE/"static/mvp-final-001-20261218T033807Z"
CHECK=SITE/"checks"
for module in (joint,pair,evidence,schedule_candidate,runfix):
    module.COUNT,module.PERIOD=25,200*MS

def limit(n):
    require(n<26,"LIMIT_26")

class LimitedHost(port.Host):
    def send105(self,h):
        limit(self._calls)
        return super().send105(h)

class Scheduled(schedule_candidate.DeadlineTrial):
    def exchange(self,h,slot,due):
        limit(len(self.req))
        return super().exchange(h,slot,due)

# 保留原选帧规则，仅在同一槽内扩展到 100 ms。
original=pair.choose
def choose(k,start,end,candidates,state):
    s=original(k,start,end,candidates,state)
    if s["status"]=="OUTSIDE_50MS":
        s["status"]="OUTSIDE_100MS"
        for f in candidates:
            ns=f["camera_ns"]
            gap=ns-state["rx_ns"]
            if 0<=gap<=100*MS and ns<min(end,start+(k+1)*pair.PERIOD):
                s.update(status="HOST_PAIR",camera=f,host_gap_ms=gap/MS,
                    camera_grid_ms=(ns-s["center_ns"])/MS,paired_index=state["index"])
                break
    return s
pair.choose=choose

def live():
    page=livefix.live().decode()
    for old,new in (("RX06-FIX-001","MVP-FINAL-001"),("10 秒","5 秒"),("10 Hz","5 Hz"),
                    (" / 101"," / 26"),(" / 100 帧"," / 25 帧"),('data.count+"%"','data.count*4+"%"')):
        page=page.replace(old,new)
    return page.encode()
