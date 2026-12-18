"""Test only the new layout and split bookkeeping. No device calls."""
import whole as w,tempfile,subprocess
from types import SimpleNamespace
from multi_task import ACTIVE,TASKS,LAYOUTS,SPLITS
root=w.Path(tempfile.mkdtemp(dir=w.ROOT.parent/"M2-011/checks"))
r=w.MultiEpisode(root,None)
def choose(k,c):r.mark(dict(take=r.path.name,layout=k,code=c))
try:choose('F','01')
except RuntimeError:pass
else:raise AssertionError
assert ''.join(LAYOUTS.values())=='红绿蓝绿蓝红蓝红绿红蓝绿绿红蓝蓝绿红'
def record(k,c,success):
    choose(k,c)
    assert r.task['language']==TASKS[c]['language'] and r.task['order']==LAYOUTS[k]
    r.path.mkdir()
    w.e.put(r.path/'summary.json',dict(kind=w.e.SYN,task=r.task))
    r.phase="saved"
    r.trial=SimpleNamespace(receipt={'closed':True})
    r.paired=20
    r.report=dict(actions=19,windows10=10,motion_span=[0,19])
    r.mark(dict(take=r.path.name,outcome="成功" if success else "失败"))
record('A','01',False)
record('A','01',True)
for k in ACTIVE:
    for c in TASKS:record(k,c,True)
r=w.MultiEpisode(root,None)
d=w.e.read(root/'progress.json')
assert d['completed']==30 and d['success']['A']['01']==2 and d['episodes']['failed']==['EP-000001']
assert [len(d['episodes'][s]) for s in ('train','validation','test')]==[19,6,6]
assert len(set(sum(d['episodes'].values(),[])))==32
ui=w.WholePanel(r,None)
with ui.srv:
    h=ui.html.decode()
    assert 'id="layout"' in h and 'value="F" disabled' in h and '"X-Layout":currentLayout' in h
    subprocess.run(['node','--check'],input=h.split('<script>')[-1].split('</script>')[0],check=True,text=True)
print("LAYOUT_OK",root)
