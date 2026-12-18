import argparse
import json
from pathlib import Path
import statistics
import sys
import time
import uuid

root=Path(r'F:\VLA_Resources\Camera\CAM-001')
run=Path(sys.argv[3])
sys.path.insert(0,str(root/'Software'/'tools'))
import cv2
import local_frame_transport as mailbox
import jpeg_transport
from capture_core import negotiated,read_frame
from contextlib import contextmanager

mailbox.MAX_BYTES=8*1024*1024
encoding=sys.argv[4] if len(sys.argv)>4 else "raw"
cv2.setNumThreads(2)
index=int(sys.argv[1])
identity=sys.argv[2]
assert 'vid_05a3&pid_9230' in identity.lower()

def save(name,data):
    dest=run/name
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2),encoding='utf8')
    tmp.replace(dest)

def clock_exchange():
    for name in ('before','after'):
        for i in range(5):
            key=f'clock-{name}-{i}'
            req=run/(key+'.request')
            deadline=time.monotonic()+15
            while not req.exists():
                if time.monotonic()>deadline: raise RuntimeError('WSL clock probe timed out')
                time.sleep(.004)
            t2=time.time_ns()
            save(key+'.response',{'receive_ns':t2,'reply_ns':time.time_ns()})
        if name=='before': return

@contextmanager
def open_mjpg(width, height, fps):
    camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    try:
        if not camera.isOpened():
            raise RuntimeError('CAM-001 could not be opened')
        settings = {}
        for label, prop, value in (
            ('width', cv2.CAP_PROP_FRAME_WIDTH, width),
            ('height', cv2.CAP_PROP_FRAME_HEIGHT, height),
            ('fps', cv2.CAP_PROP_FPS, fps),
            ('fourcc', cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG')),
        ):
            settings[label] = bool(camera.set(prop, value))
        yield camera, settings
    finally:
        camera.release()


def check(label,width,height,seconds,fps=30,target_hz=None):
    stream=label+'-'+uuid.uuid4().hex
    info=dict(label=label,stream_id=stream,identity=identity,index=index,target=[width,height,fps,'MJPG'])
    times=[]
    sent=0
    errors=0
    read_errors=0
    offered=0
    next_sample=None
    repeated=0
    previous_frame=None
    try:
        with open_mjpg(width,height,fps) as (cam,properties):
            info.update(driver=negotiated(cam),property_set=properties)
            for i in range(8):
                frame,_=read_frame(cam)
            info['decoded_shape']=list(frame.shape)
            if frame.shape[:2]!=(height,width):
                raise RuntimeError('decoded dimensions differ from requested dimensions')
            if info['driver']['fourcc'] != 'MJPG':
                raise RuntimeError('device did not negotiate MJPG')
            info["transport"]=encoding
            info["target_sample_hz"]=target_hz
            save(label+'.start.json',info)
            if encoding == 'fov':
                jpeg_transport.publish(run/f'{label}.jpgbox', frame, stream_id=stream,
                                       sequence=0, monotonic_ns=time.monotonic_ns(), wall_ns=time.time_ns())
            start=time.monotonic()
            while seconds is None or time.monotonic()-start < seconds:
                if encoding == "preview" and (run/"stop").exists():
                    break
                try:
                    frame,monotonic=read_frame(cam)
                    wall=time.time_ns()
                except RuntimeError:
                    read_errors+=1
                    if read_errors>=10: raise
                    continue
                if frame.shape[:2]!=(height,width): raise RuntimeError('frame dimension changed')
                sequence=len(times)
                times.append(monotonic)
                if encoding == "fov":
                    continue
                if target_hz:
                    if previous_frame is not None and cv2.norm(frame, previous_frame, cv2.NORM_INF) == 0:
                        repeated += 1
                        continue
                    previous_frame = frame.copy()
                    period = round(1e9 / target_hz)
                    if next_sample is None:
                        next_sample = monotonic
                    if monotonic < next_sample:
                        continue
                    next_sample += ((monotonic-next_sample)//period + 1)*period
                offered+=1
                metadata=dict(stream_id=stream,sequence=sequence,monotonic_ns=monotonic,wall_ns=wall, sample_sequence=offered)
                try:
                    if encoding in ('jpeg', 'sample', 'soak', 'preview'):
                        name = f'{offered:06d}.jpgbox' if encoding in ('sample', 'soak') else 'latest-frame.jpgbox'
                        jpeg_transport.publish(run/name,frame,**metadata)
                    else:
                        rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
                        mailbox.publish(run/'latest-frame.bin', rgb, stream_id=stream, sequence=sequence,
                                        monotonic_ns=monotonic, wall_ns=wall)
                    sent+=1
                except OSError:
                    errors+=1
            info['timed_seconds']=time.monotonic()-start
    except (RuntimeError,cv2.error,OSError) as err:
        info['error']=str(err)
    gaps=[(b-a)/1e6 for a,b in zip(times,times[1:])]
    info.update(captured=len(times),sent=sent,send_errors=errors,read_errors=read_errors,
                fps=(len(times)-1)*1e9/(times[-1]-times[0]) if len(times)>1 else None,
                longest_capture_gap_ms=max(gaps,default=None),median_capture_gap_ms=statistics.median(gaps) if gaps else None,
                offered=offered,repeated_reads=repeated)
    save(label+'.result.json',info)
    print(json.dumps(info),flush=True)
    return info

if encoding == 'preview':
    parser = argparse.ArgumentParser()
    parser.add_argument('--keep-open', action='store_true')
    parser.add_argument('--size', default='1280x720')
    options = parser.parse_args(sys.argv[5:])
    width, height = map(int, options.size.split('x'))
    duration = None if options.keep_open else 300
    result = check('preview', width, height, duration, target_hz=20)
    sys.exit(1 if result.get('error') else 0)

if encoding == 'fov':
    sizes = [(320, 240), (640, 480), (800, 600), (960, 720), (1024, 768),
             (1280, 960), (1280, 1024), (1440, 1080), (1600, 1200), (1280, 720), (1920, 1080)]
    if sys.argv[5:]:
        sizes = [tuple(map(int, size.split('x'))) for size in sys.argv[5:]]
    results = [check(f'{w}x{h}', w, h, 1.5) for w, h in sizes]
    save('modes-extra.json' if sys.argv[5:] else 'modes.json', results)
    sys.exit(0 if any(r['captured'] and not r.get('error') for r in results) else 1)

clock_exchange()
modes=[]
if encoding in ('sample','soak'):
    modes.append(check('720p-20Hz',1280,720,600 if encoding=='soak' else 30,target_hz=20))
else:
    for label,width,height in [('480p',640,480),('720p',1280,720),('1080p',1920,1080)]:
        modes.append(check(label,width,height,15))
passing=[x for x in modes if x['captured'] and not x.get('error')]
for i in range(5):
    key=f'clock-after-{i}'
    req=run/(key+'.request')
    deadline=time.monotonic()+15
    while not req.exists():
        if time.monotonic()>deadline: raise RuntimeError('WSL final clock probe timed out')
        time.sleep(.004)
    t2=time.time_ns()
    save(key+'.response',{'receive_ns':t2,'reply_ns':time.time_ns()})
save('windows.done',{'modes':len(modes),'passing':len(passing)})
if not passing:
    sys.exit(1)
