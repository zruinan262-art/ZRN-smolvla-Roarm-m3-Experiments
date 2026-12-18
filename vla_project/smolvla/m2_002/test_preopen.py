"""Only allow manual staging after a visual stop before the first open."""
import whole as w
from unittest.mock import patch
from types import SimpleNamespace
import tempfile
base=w.ROOT.parent/"M2-010.1"
r=w.AssistedEpisode(base/"HUMAN_ASSISTED",None)
r.prepare_r1(after_visual=True)
assert r.status()["ready"] and not r.status()["opened"]
ui=w.WholePanel(r,None)
with ui.srv:
    assert ui.onsite.used and b'id="rearm"' in ui.html
    log=w.e.read(r.path.with_name("M2-010.1-R1")/"session.json")
    r.path=w.Path(tempfile.mkdtemp(dir=base/"checks"))/r.path.name
    r.path.mkdir()
    w.e.put(r.path/"session.json",log)
    r.phase="fault"
    r.reason="VISUAL_CHANGE"
    r.finished.set()
    r.trial=SimpleNamespace(receipt=log)
    action={"prepare":r.path.name}
    for changes in [dict(opened=True),dict(attempts=1),dict(requests=[1]),dict(reason="PAGE_LOST"),dict(serial_errors=[1])]:
        with patch.dict(log,changes):
            try:r.mark(action)
            except RuntimeError:pass
            else:raise AssertionError
    with patch.object(r,"verify_release"),patch("sync_control.threading.Thread") as worker:
        assert r.can_prepare()
        r.mark(action)
        assert r.status()["ready"] and not r.trial and r.path.name.endswith("-R3")
        worker.assert_not_called()
print("PREOPEN_OK")
