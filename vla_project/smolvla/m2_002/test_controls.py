"""无设备路由，复用模拟 HTTP 测试。"""
import whole as w, tempfile
from unittest.mock import patch
from pathlib import Path
root=Path(tempfile.mkdtemp(dir=w.ROOT/"checks"))
with patch.object(w,"ROOT",root/"M2-002"):
    rec=w.Episode(w.ROOT)
    ui=w.WholePanel(rec,lambda *_:({},b""))
    assert ui.onsite.action is w.Release and ui.onsite.path==root/"M2-006-OFF"
    assert b'id="init"' in ui.html and b'M2-006' in ui.html
    assert not rec.released
    assert b'20 \xe7\xa7\x92' not in ui.html
    assert not ui.onsite.trial
    ui.srv.server_close()
    from types import SimpleNamespace
    site=ui.onsite
    def fake(*args):
        return SimpleNamespace(receipt=dict(closed=True,release_written=True,reason=None),after=dict(torque=[0]*6),
                               run_once=lambda:None,result="模拟卸力")
    site.active=True
    with patch("release_once.station.source"),patch("release_once.LocalPort"),patch.object(site,"action",w.Release),patch.object(w.Release,"__new__",side_effect=fake):
        site.run()
        assert rec.released and site.action is w.Init and site.path==root/"M2-006-INIT"
    rec.phase="recording"
    assert not site.available()
    rec.phase="saving"
    assert not site.available()
    print("M2-006_INTERLOCK_OK")
