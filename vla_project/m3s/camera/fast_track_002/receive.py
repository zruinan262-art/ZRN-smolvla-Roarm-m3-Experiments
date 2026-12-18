import json
from pathlib import Path
import statistics
import sys
import time
import numpy as np
run=Path('/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-001')
sys.path.insert(0,str(run.parents[1]/'Software'/'tools'))
run=Path(sys.argv[1])
import local_frame_transport as mailbox
import jpeg_transport
encoding=sys.argv[2] if len(sys.argv)>2 else "raw"
mode_count=1 if encoding in ("sample","soak") else 3
mailbox.MAX_BYTES=8*1024*1024

def calibrate(name):
    probes=[]
    for i in range(5):
        stem=f'clock-{name}-{i}'
        start=time.time_ns()
        (run/(stem+'.request')).touch(exist_ok=False)
        deadline=time.monotonic()+45
        path=run/(stem+'.response')
        while not path.is_file():
            if time.monotonic()>deadline: raise RuntimeError('No response from CAM-001 publisher')
            time.sleep(.003)
        t4=time.time_ns()
        reply=json.loads(path.read_text())
        t2,t3=reply['receive_ns'],reply['reply_ns']
        rtt=t4-start-(t3-t2)
        if rtt>=0 and t3>=t2:
            probes.append(dict(offset_ns=(t2-start+t3-t4)/2,uncertainty_ns=rtt/2,
                               wsl_send_ns=start,win_receive_ns=t2,win_reply_ns=t3,wsl_receive_ns=t4))
    return min(probes,key=lambda x:x['uncertainty_ns'])

before=calibrate('before')
observed={}
position=None
last_changed=time.monotonic()
last=None
seen_files=set()
next_file=1
deadline=time.monotonic()+(675 if encoding=="soak" else 470)
while not (run/'clock-after-0.response').exists():
    if time.monotonic()>deadline: raise RuntimeError('CAM-001 test did not complete')
    if not (run/'clock-after-0.request').exists():
        # A result means the Windows side can now accept the final clock probes.
        results=list(run.glob('*.result.json'))
        if len(results)==mode_count:
            break
    if encoding in ('sample', 'soak'):
        if encoding == 'sample':
            pending = sorted(set(run.glob('*.jpgbox'))-seen_files)
        else:
            candidate = run/f'{next_file:06d}.jpgbox'
            pending = [candidate] if candidate.is_file() else []
            if not pending:
                # Ordinarily take the next index; scan only after a gap or at completion.
                results_ready = (run/'720p-20Hz.result.json').is_file()
                if results_ready or time.monotonic()-last_changed > .20:
                    pending = sorted(set(run.glob('*.jpgbox'))-seen_files)
        for item in pending:
            frame,meta=jpeg_transport.receive(item)
            seen_files.add(item)
            next_file = max(next_file, int(item.stem)+1)
            last_changed=time.monotonic()
            position=True
            observed.setdefault(meta['stream_id'],{})[meta['sequence']] = (time.time_ns(),meta['wall_ns'])
        if not pending:
            time.sleep(.004)
        continue
    try:
        path=run/('latest-frame.jpgbox' if encoding=='jpeg' else 'latest-frame.bin')
        stat=path.stat()
        sig=(stat.st_ino,stat.st_mtime_ns,stat.st_ctime_ns,stat.st_size)
        if sig==position:
            time.sleep(.004)
            continue
        frame,meta=(jpeg_transport.receive(path) if encoding=="jpeg" else mailbox.receive(path))
        rx=time.time_ns()
        position=sig
        last_changed=time.monotonic()
    except (FileNotFoundError,PermissionError,OSError):
        time.sleep(.005)
        continue
    key=(meta['stream_id'],meta['sequence'])
    if last==key: continue
    last=key
    observed.setdefault(key[0],{})[key[1]]=(rx,meta['wall_ns'])

after=calibrate('after')
output=dict(clocks={'before':before,'after':after},streams={})
for path in sorted(run.glob('*.result.json')):
    report=json.loads(path.read_text())
    data=observed.get(report['stream_id'],{})
    if not data: continue
    rxtimes=[a for a,b in data.values()]
    low,high=min(rxtimes),max(rxtimes)
    offset=statistics.mean([before['offset_ns'],after['offset_ns']])
    delays=[(a-b+offset)/1e6 for a,b in data.values()]
    output['streams'][report['label']]=dict(received=len(data),published=report['sent'],
        missing_published=report['sent']-len(data),drop_rate=(report['sent']-len(data))/report['sent'],
        offered=report['offered'], publish_errors=report['send_errors'],
        end_to_end_missing=report['offered']-len(data),
        longest_receive_gap_ms=max(((b-a)/1e6 for a,b in zip(rxtimes,rxtimes[1:])),default=None),
        received_fps=(len(data)-1)*1e9/(high-low) if high>low else None,
        capture_to_receive_ms_median=statistics.median(delays),
        capture_to_receive_ms_p95=float(np.percentile(delays,95)),
        timing_uncertainty_ms=(max(before['uncertainty_ns'],after['uncertainty_ns'])+abs(before['offset_ns']-after['offset_ns'])/2)/1e6)
if observed:
    output['latency_samples']={k:{str(seq):list(pair) for seq,pair in vals.items()} for k,vals in observed.items()}
with (run/'wsl-receiver.json').open('x',encoding='utf8') as f: json.dump(output,f,indent=2)
print(json.dumps(output,indent=2))
