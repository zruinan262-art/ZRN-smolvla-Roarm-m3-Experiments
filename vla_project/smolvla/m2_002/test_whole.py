"""只用虚拟时钟和本地 HTTP，验证互锁，不打开设备。"""
from whole import *
import threading,http.client,tempfile
assert os.name!="nt" and __debug__
def rejected(fn):
    try:fn()
    except (ValueError,RuntimeError):return
    raise AssertionError("应当拒绝")
locked=WholeRecorder()
for op in ("start","release","restore","unlock","recover","torque","replay"):
    rejected(lambda:locked.command(op))
ui=WholePanel(locked,lambda *_:({},b''))
threading.Thread(target=ui.srv.serve_forever,daemon=True).start()
def post(op):
    con=http.client.HTTPConnection(ui.address,timeout=2)
    con.request("POST","/"+op,headers={"Origin":"http://"+ui.address,"X-Observe":"M2"})
    response=con.getresponse()
    response.read()
    con.close()
    return response.status
try:
    for op in ("release","restore","enable","recover","motion","torque","replay","close"):
        assert post(op)==403
    assert post("start")==409
finally:
    ui.srv.shutdown()
    ui.srv.server_close()
now=[10**10]
ready=[True]
def trial():
    r=WholeRecorder(lambda:ready[0],lambda:now[0],Path(tempfile.mkdtemp(dir=ROOT/"checks")))
    r.command("start")
    return r
manual=trial()
now[0]+=100*MS
manual.command("stop")
assert manual.phase=="pending" and manual.reason is None
rejected(lambda:manual.command("restore"))
loss=trial()
ready[0]=False
loss.poll()
assert loss.phase=="fault"
ready[0]=True
rejected(lambda:loss.command("start"))
quiet=trial()
now[0]+=501*MS
quiet.poll()
assert quiet.phase=="fault"
explicit=trial()
explicit.on_source_error("COM_ERROR")
assert explicit.phase=="fault"
html=ui.html
assert all(x in html for x in [b'id="release">',b'id="restore">',b'id="start"',b'id="stop"',b'id="save"',b'id="trajectory"'])
assert b'navigator.serial' not in html and b'/restore' not in html and b'/release' not in html
(ROOT/"checks/standby.html").write_bytes(html)
print("LOCKS_OK",manual.phase,loss.reason,quiet.reason,explicit.reason)
# 仅用已归档的首个采样槽，验证手动停止、保存及三维文件导出，禁止重放。
from record_m2 import SOURCE
log=e.read(SOURCE/"handle.json")
now[0]=log["start_ns"]
rec=trial()
flow=Feed(rec,lambda *_:({},b""))
r=log["requests"][1]
flow.accepted(r)
f=next(x for x in e.read(SOURCE/"data/camera.json") if x["camera_ns"]>=r["rx_ns"])
flow.image(f,(SOURCE/"data/source"/f'{f["seq"]:06}.jpg').read_bytes())
now[0]+=200*MS
rec.command("stop")
rec.command("save")
s=e.read(rec.path/"summary.json")
assert s["id"]==rec.experiment_id and s["paired"]==1 and not s["complete"] and not s["training_eligible"]
assert (rec.path/"review.html").is_file()
print("STOP_SAVE_OK",rec.path)
