"""Only isolated synthetic exports and mock worker threads. Never opens equipment."""
import whole as w
from multi_task import TASKS,extract
import json,shutil,tempfile,subprocess,time
from types import SimpleNamespace
from unittest.mock import patch

def refuse(fn):
    try:fn()
    except (RuntimeError,ValueError):return
    raise AssertionError('accepted')
root=w.ROOT.parent/'M2-011'
checks=root/'checks'
checks.mkdir(parents=True,exist_ok=True)
work=w.Path(tempfile.mkdtemp(dir=checks))
src=w.ROOT/'checks/tmpcfqagszm/M2-006'
def session():
    return w.MultiEpisode(work,None)
rec=session()
assert not rec.counts
ui=w.WholePanel(rec,None)
with ui.srv:
    html=ui.html.decode()
    assert html.count('<button data-code=')==6 and all(t['language'] in html for t in TASKS.values())
    assert 'X-Take' in html and ui.onsite.used
    js=html.split('<script>')[-1].split('</script>')[0]
    subprocess.run(['node','--check'],input=js,text=True,check=True)
    assert 'id="optionalMarks"' not in html
print(work,flush=True)
orig=list(map(json.loads,(src/'sync.jsonl').read_bytes().splitlines()))[:13]
def select(key):rec.mark(dict(take=rec.path.name,code=key,layout="A"))
def outcome(s):rec.mark(dict(take=rec.path.name,outcome=s))
refuse(lambda:select('00'))
with patch('sync_control.threading.Thread') as worker:
    refuse(lambda:rec.command('start'))
    worker.assert_not_called()
    rec.released=True; rec.receipt_dir=work/"mock-web-check"  # no device worker
    for n,code in enumerate(TASKS,1):
        select(code)
        assert rec.path.name==f'EP-{n:06d}' and rec.task['language']==TASKS[code]['language']
        rec.visible=time.monotonic()
        rec.command("start")
        assert worker.return_value.start.call_count==n
        refuse(lambda:select('01'))
        rec.command('stop')
        rec.path.mkdir()
        rows=json.loads(json.dumps(orig))
        for j,x in enumerate(rows):
            assert x['paired_index'] is not None
            shutil.copyfile(src/x['image'],rec.path/x['image'])
            x['state']['q'][0]=.01*j
            x['state']['q_deg'][0]=.01*j*180/3.14159265
            x['state']['wire_rad'][0]=.01*j
            x['state']['q'][2]=1.
            x['state']['wire_rad'][2]=1.
            x['state']['q_deg'][2]=180/3.14159265
            x['camera']['camera_ns']=x['state']['rx_ns']+20000000
            x['host_gap_ms']=20.
        rec.frames=[r['camera'] for r in rows]
        rec.paired=len(rows)
        rec.trial=SimpleNamespace(start=rows[0]['tx_ns'],receipt={'closed':True,'opened':True},req=[],phase='closed')
        rec.end=rows[-1]['rx_ns']+80000000
        rec.export(rows,dict(kind=w.e.SYN,skipped=[],requests=[]),None)
        rec.phase="saved"
        refuse(lambda:select('01'))
        assert rec.report['actions']==12 and rec.report['windows10']==3,rec.report
        assert TASKS[code]['language'] in (rec.path/'review.html').read_text()
        outcome('失败' if n==2 else '成功')
        refuse(lambda:outcome('成功'))
        assert rec.status()['review']
    assert sum(rec.counts.values())==5 and not rec.counts['02']
    r=session()
    assert r.counts==rec.counts and r.path.name=='EP-000007'
    assert worker.return_value.start.call_count==6
    print('SIX_OK',rec.counts,flush=True)
a=w.ROOT.parent/'M2-010.1/HUMAN_ASSISTED/M2-010.1-R2'
rows=list(map(json.loads,(a/'sync.jsonl').read_bytes().splitlines()))[285:401]
for i,x in enumerate(rows):x['slot']=i
result=extract(work,rows,dict(code='01'),rec.limits)
assert result['actions']==71 and result['windows10']==16,result
print('R2 regression',result)
