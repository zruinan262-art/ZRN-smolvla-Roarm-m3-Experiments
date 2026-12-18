"""No equipment. Validate one-time receipt handoff and start/stop buttons."""
import whole as w,release_once as ro,tempfile,shutil
from unittest.mock import patch
from types import SimpleNamespace
src=w.ROOT.parent/"M2-010.1"
root=w.Path(tempfile.mkdtemp(dir=src/"checks"))
rec=w.AssistedEpisode(root/"HUMAN_ASSISTED",None)
rec.task["initial"]="模拟"
rec.visible=w.time.monotonic()
with patch("sync_control.threading.Thread") as thread:
    try:rec.command("start")
    except RuntimeError:pass
    else:raise AssertionError
    thread.assert_not_called()
site=w.Onsite(rec,root)
fake=SimpleNamespace(receipt={"closed":True,"opened":True,"reason":None,"release_written":True},
    after={"torque":[0]*6},committed=True,result="mock",run_once=lambda:None)
with patch.object(ro.station,"source",lambda:None),patch.object(ro,"LocalPort",lambda:None),patch.object(ro,"Release",return_value=fake) as cls:
    site.action=cls
    site.run()
assert site.used and rec.released and rec.phase=="ready"
shutil.copytree(src/"M2-010.1-OFF",root/"M2-010.1-OFF")
rec=w.AssistedEpisode(root/"HUMAN_ASSISTED",None)
rec.resume_unused_recording()
ui=w.WholePanel(rec,None)
with ui.srv:
    assert rec.status()["ready"] and rec.released and ui.onsite.used
    rec.visible=w.time.monotonic()
    with patch("sync_control.threading.Thread") as thread:
        rec.command("start")
        thread.return_value.start.assert_called_once()
        rec.command("stop")
        assert rec.phase=="saving"
    try:w.AssistedEpisode(root/"HUMAN_ASSISTED",None).resume_unused_recording()
    except FileExistsError:pass
    else:raise AssertionError
print("OK")
