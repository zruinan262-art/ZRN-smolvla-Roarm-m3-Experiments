"""只读历史模拟样本，验证标注、回看与质量报告。无相机或串口。"""
import sys
import whole as w, tempfile,json,shutil,http.client,threading
from unittest.mock import patch
from types import SimpleNamespace
from ball_task import STAGES,LANG
src=w.ROOT/"checks/tmpcfqagszm/M2-006"
log=w.e.read(src/"session.json")
assert log["kind"]==w.e.SYN
assisted=sys.argv[1:]==["assisted"]
base=w.ROOT.parent/("M2-010.1/checks" if assisted else "M2-010/checks")
base.mkdir(parents=True,exist_ok=True)
root=w.Path(tempfile.mkdtemp(dir=base))
x=(w.AssistedEpisode if assisted else w.BallEpisode)(root,None)
ui=w.WholePanel(x,None)
def post(msg):
    c=http.client.HTTPConnection(ui.address,timeout=3)
    c.request("POST","/task",json.dumps(msg).encode(),{"Content-Type":"application/json","X-Observe":"M2","X-M2-Static":x.token,"Origin":"http://"+ui.address})
    res=c.getresponse()
    res.read()
    c.close()
    return res.status
with ui.srv:
    th=threading.Thread(target=ui.srv.serve_forever,daemon=True)
    th.start()
    try:
        if assisted:
            assert ui.onsite.path.name=="M2-010.1-OFF" and not x.released
            assert post({"assist":"辅助打开"})==409
        assert post({"stage":"抓取"})==409 and post({"initial":""})==409
        assert post({"initial":"模拟桌面右侧"})==200
        assert post({"outcome":"成功"})==409
    finally:ui.srv.shutdown()
html=ui.html.decode()
assert LANG in html and 'id="ballSet"' in html and "ballStatus(s)" in html
(root/"ui.js").write_text(html.split("<script>")[-1].split("</script>")[0])
rows=list(map(json.loads,(src/"sync.jsonl").read_bytes().splitlines()))
x.path.mkdir()
x.phase="recording"
for i,label in enumerate(STAGES):
    with patch("ball_task.time.monotonic_ns",return_value=rows[i*16]["rx_ns"]):
        x.mark({"stage":label})
        if assisted and label=="抓取":x.mark({"assist":"辅助闭合"})
        if assisted and label=="释放":x.mark({"assist":"辅助打开"})
for f in rows:
    if f["image"]:shutil.copyfile(src/f["image"],x.path/f["image"])
stats=w.e.read(src/"summary.json")
x.frames=w.e.read(src/"frames.json")
x.paired=stats["paired"]
x.trial=SimpleNamespace(start=stats["start_ns"])
x.end=stats["stop_ns"]
x.export(rows,log,None)
x.phase="saved"
if assisted:
    assert "HUMAN_ASSISTED" in html and "人工辅助夹持" in html
    assert rows[16]["assist_event"]=="辅助闭合" and rows[64]["assist_event"]=="辅助打开"
    x.mark({"outcome":"失败","grasp":"人工辅助夹持"})
    assert w.e.read(x.path/"quality.json")["training_eligible"] is False
else:x.mark({"outcome":"失败"})
assert w.e.read(x.path/"outcome.json")["outcome"]=="失败"
assert all(v["pairs"] for v in w.e.read(x.path/"quality.json")["coverage"].values())
assert LANG in (x.path/"review.html").read_text()
print(x.path)
