"""001.2 从每个真实回合的封存与复核索引生成只读台账，独立统计成果、缺失环节和失败原因。"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import uuid

from common import PROJECT,OUT,LOCK,read,write,sha,inside
from intake import safe_id
from protocol import STAGES,REAL,require


def summarize(items):
    return dict(attempts=len(items),outcomes=dict(Counter(i["outcome"] for i in items)),
                manual_reported_success=sum(i["outcome"]=="SUCCESS" for i in items),
                complete=sum(i["complete"] for i in items),
                qualified=sum(i["qualified"] for i in items),
                completion_fraction=sum(i["complete"] for i in items)/len(items) if items else "暂无试录",
                missing_stages=dict(Counter(s for i in items for s in i["missing_stages"])),
                failed_during=dict(Counter(i["last_observed_stage"] for i in items if not i["qualified"])),
                reasons=dict(Counter(i["reason"] for i in items if not i["qualified"])),
                autonomous_success_rate="未测试")


def collect():
    root=PROJECT/"raw"/REAL
    items=[]
    for file in sorted(root.glob("*/ep-*/session.json")):
        path=inside(file,root).parent
        episode=safe_id(path.name)
        run=safe_id(path.parent.name)
        where=PROJECT/"reports"/run
        accepted=where/"accepted"/(episode+".json")
        rejected=where/"quarantine"/(episode+".json")
        try:
            m=read(file)
            require(m["episode"]==episode and m["kind"]==REAL and m["run_id"]==run,"SOURCE")
            flags=m["markers"]
            missing=[stage for stage in STAGES if stage not in flags]
            last=next((s for s in STAGES[-2::-1] if s in flags),"UNKNOWN")
            complete=(not missing and m["status"]=="CLOSED" and not m["interruptions"] and
                      all(a<b for a,b in zip([flags[s] for s in STAGES[:-1]],[flags[s] for s in STAGES[1:]])))
            verified=False
            reason=m.get("failure") or "PENDING_REVIEW"
            if rejected.is_file():
                reason=m.get("failure") or read(rejected)["reason"]
            elif accepted.is_file():
                passed=read(accepted)
                verified=(passed["passed"] is True and complete and m["outcome"]=="SUCCESS" and
                          passed["raw"]==str(path) and passed["manifest_sha256"]==sha(path/"COMMITTED.json"))
                reason="PASS" if verified else "LINEAGE"
            item=dict(episode=episode,run_id=run,raw=str(path),outcome=m["outcome"],complete=complete,
                      qualified=verified,last_observed_stage=last,missing_stages=missing,reason=reason)
        except (KeyError,ValueError,OSError,TypeError):
            item=dict(episode=episode,run_id=run,raw=str(path),outcome="UNKNOWN",complete=False,qualified=False,
                      last_observed_stage="UNKNOWN",missing_stages=STAGES,reason="UNREADABLE_RAW_OR_INDEX")
        items.append(item)
    return dict(kind=REAL,summary=summarize(items),items=items,scope="new CAPTURE only, never a training list",**LOCK)


if __name__=="__main__":
    report=collect()
    name=OUT/"inventory"/("capture-"+uuid.uuid4().hex[:8]+".json")
    write(name,report)
    print(report["summary"])
    print(name)
