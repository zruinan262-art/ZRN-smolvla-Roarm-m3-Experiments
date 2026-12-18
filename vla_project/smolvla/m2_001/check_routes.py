"""离线校验网页权限边界和按钮状态，使用内存数据，不访问 Windows。"""
from station_m2 import *
import threading,tempfile
assert os.name!="nt" and __debug__
def unavailable(shown,visible):
    return dict(seq=0),b""
ui=Panel(Recorder(),unavailable)
threading.Thread(target=ui.srv.serve_forever,daemon=True).start()
def request(method,path,origin=None):
    c=http.client.HTTPConnection(ui.address,timeout=3)
    c.request(method,path,headers={"Origin":origin or "http://"+ui.address,"X-Observe":"M2"})
    r=c.getresponse()
    body=r.read()
    c.close()
    return r.status,body
try:
    assert request("POST","/start","http://example.invalid")[0]==403
    for path in ("torque","close","motion","unlock","replay","arm"):
        assert request("POST","/"+path)[0]==403
    for path in ("start","stop","save","discard"):
        assert request("POST","/"+path)[0]==409
    assert request("GET","/review")[0]==404
    assert json.loads(request("GET","/status")[1])["phase"]=="locked"
    (ROOT/"checks/standby.html").write_bytes(request("GET","/")[1])
    ui.rec=Recorder(Path(tempfile.mkdtemp(dir=ROOT/"checks")),lambda:True)
    for op,phase in [("start","recording"),("stop","pending"),("discard","discarded")]:
        assert json.loads(request("POST","/"+op)[1])["phase"]==phase
    print("HTTP_OK")
finally:
    ui.srv.shutdown()
    ui.srv.server_close()
