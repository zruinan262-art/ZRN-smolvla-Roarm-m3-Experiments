"""仅本机模拟会话。替换工作线程，不创建 LocalPort 或读取图像。"""
import whole as w
from pathlib import Path
import urllib.request as web,urllib.error,tempfile,threading,time,json,uuid
from unittest.mock import patch
root=Path(tempfile.mkdtemp(dir=w.ROOT/"checks"))
rec=w.Sync(root)
rec.visible=time.monotonic()
ui=w.WholePanel(rec,lambda *_:({},b""))
ui.onsite=w.Onsite(rec,root)
site=ui.onsite
url="http://"+ui.address
threading.Thread(target=ui.srv.serve_forever,daemon=True).start()
headers={"Origin":url,"X-M2-Static":rec.token,"X-Tab":str(uuid.uuid4()),"X-Observe":"M2","Sec-Fetch-Site":"same-origin","X-Visible":"1"}
def req(op,**changes):
    try:
        with web.urlopen(web.Request(url+"/"+op,headers={**headers,**changes},method="GET" if op=="status" else "POST")) as f:
            return json.load(f)["off"] if op=="status" else f.status
    except urllib.error.HTTPError as err:return err.code
with patch.object(site,"run",lambda:None):
    assert req("onsite/prepare",Origin="http://example.org")==403
    assert req("onsite/prepare",**{"X-M2-Static":"old"})==403
    assert req("onsite/commit")==403
    headers["X-Onsite"]="checked"
    assert req("onsite/commit")==409
    assert req("onsite/prepare")==200
    assert req("start")==409 and req("onsite/prepare")==409
    site.nonce="mock"
    site.until=time.monotonic()+2
    assert req("status")["nonce"]=="mock"
    assert req("status",**{"X-Tab":"other"})["nonce"] is None
    assert req("onsite/commit",**{"X-Nonce":"mock","X-Onsite":""})==403
    assert req("onsite/commit",**{"X-Nonce":"bad"})==409
    assert req("onsite/commit",**{"X-Nonce":"mock"})==200
    assert req("onsite/commit",**{"X-Nonce":"mock"})==409
    assert site.accepted
ui.srv.shutdown()
print("SESSION_OK")
