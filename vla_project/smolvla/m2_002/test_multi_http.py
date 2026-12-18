"""HTTP boundary test without any device thread."""
import whole as w, tempfile,json,threading,time,http.client
from unittest.mock import patch
root=w.Path(tempfile.mkdtemp(dir=w.ROOT.parent/'M2-011/checks'))
r=w.MultiEpisode(root,None)
ui=w.WholePanel(r,None)
server=threading.Thread(target=ui.srv.serve_forever,daemon=True)
server.start()
def post(url,body=None,code="06"):
    c=http.client.HTTPConnection(ui.address,timeout=3)
    c.request("POST",url,json.dumps(body) if body else None,{"Origin":"http://"+ui.address,"Content-Type":"application/json","X-Observe":"M2","X-M2-Static":r.token,"X-Take":"EP-000001","X-Task":code,"X-Layout":"A"})
    rep=c.getresponse()
    rep.read();c.close()
    return rep.status
try:
    with patch.object(r,'run',lambda:None),patch('release_once.LocalPort',side_effect=AssertionError):
        assert post('/init/prepare')==403 and post('/onsite/prepare')==403
        assert post('/start')==409
        assert post('/task',dict(layout="A",code='06',take='EP-000001'))==200
        assert post('/start',code='01')==409
        r.visible=time.monotonic()
        assert post('/start')==409  # No current release observation
        r.released=True; r.receipt_dir=root/"mock-web-check"  # worker mocked above
        assert post('/start')==200 and r.phase=="connecting"
        assert post('/task',dict(layout="A",code='02',take='EP-000001'))==409
        assert post('/stop')==200
        assert r.task["language"]=="Put the blue ball into the right basket."
        print("HTTP_OK")
finally:
    ui.srv.shutdown();ui.srv.server_close()
