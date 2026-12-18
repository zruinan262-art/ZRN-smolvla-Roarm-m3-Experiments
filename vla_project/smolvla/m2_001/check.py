"""仅使用已封存 M1 原始数据验证记录操作，不打开设备，不播放。"""
from record_m2 import *
import tempfile,os

def deny(fn):
    try:fn()
    except (ValueError,RuntimeError):return
    raise AssertionError("未拒绝非法操作")

if __name__=="__main__":
    assert __debug__ and os.name!="nt"
    folder=Path(tempfile.mkdtemp(dir=ROOT/"checks"))
    locked=Recorder()
    for action in ("start","stop","save","discard","unlock","torque"):
        deny(lambda:locked.command(action))
    log=e.read(SOURCE/"handle.json")
    original=e.read(M1/"analysis-001/independent.json")
    assert original["closed"] and original["planned_pairs"]["100"]==25
    req=log["requests"][1:]
    frames=e.read(SOURCE/"data/camera.json")
    now=[log["start_ns"]]
    def new():
        rec=Recorder(folder,lambda:True,lambda:now[0])
        rec.command("start")
        deny(lambda:rec.command("save"))
        return rec
    bad=new()
    deny(lambda:bad.state(dict(req[0],valid=False)))
    assert bad.phase=="fault"
    bad.command("discard")
    early=new()
    now[0]+=200*MS
    early.command("stop")
    early.command("discard")
    deny(lambda:early.command("save"))
    now[0]=log["start_ns"]
    r=new()
    for q in req:r.state(q)
    for f in frames:r.frame(f,(SOURCE/"data/source"/f'{f["seq"]:06}.jpg').read_bytes())
    now[0]=log["stop_ns"]
    assert r.status()["phase"]=="pending"
    r.command("save")
    deny(lambda:r.command("discard"))
    summary=e.read(r.path/"summary.json")
    assert summary["paired"]==25 and summary["kind"]=="M1_ARCHIVE_CHECK" and not summary["training_eligible"]
    assert len(list((r.path/"source").glob("*.jpg")))==149
    print(r.path,summary["hz"],summary["paired"])
