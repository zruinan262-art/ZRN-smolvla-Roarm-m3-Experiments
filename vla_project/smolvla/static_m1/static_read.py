"""Read CAM-001 packets after one bounded Windows session. Never opens a device."""
import hashlib,json,math,sys,statistics,os
from pathlib import Path
from datetime import datetime,timezone
import numpy as np, cv2
if os.name=="nt":
    from jpeg_transport import read_packet,decode_jpeg
else:
    from m3s.camera.fast_track_002.jpeg_transport import read_packet,decode_jpeg

BASE=Path('/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z')
if os.name=='nt':BASE=Path(__file__).resolve().parent.parent
OBS=BASE/'observations'
OUT=BASE/'report'
ROOT=Path(__file__).resolve().parent
STATION=ROOT.parent/'teach_mock'
PROJECT='M3S-SMOL-TRAIN-002.7-M1'
SCOPE=dict(action_adapter='LOCKED',training_eligible=False,serial_opens=0,bytes_to_arm=0,action_targets=0)
cv2.setNumThreads(2)

def check(flag,problem):
    if not flag: raise ValueError(problem)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,doc):
    text=json.dumps(doc,ensure_ascii=False,allow_nan=False,indent=2)
    tmp=p.with_suffix(p.suffix+'.writing')
    tmp.write_text(text+'\n',encoding='utf8')
    os.replace(tmp,p)
def digest(data):return hashlib.sha256(data).hexdigest()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as file:
        for block in iter(lambda:file.read(512*1024),b''):h.update(block)
    return h.hexdigest()
def pct(xs):
    if len(xs)==0:return None
    return {n:round(float(np.percentile(xs,v)),4) for n,v in [('min',0),('p50',50),('p95',95),('max',100)]}
def guard(doc):
    check(doc.get('kind')=='REAL_STATIC_CAMERA' and doc.get('phase')==PROJECT and doc.get('joint_samples')==0 and doc.get('action_targets',0)==0 and
          all(doc.get(k)==v for k,v in SCOPE.items() if k!='action_targets'),'SCOPE_MISMATCH')
def estimate_hz(ns):
    return round((len(ns)-1)*1e9/(ns[-1]-ns[0]),4) if len(ns)>1 and ns[-1]>ns[0] else None

def check_slots(d,hz):
    guard(d)
    start,end=d['start_ns'],d['end_ns']
    check(hz in (10,20) and d['hz']==hz and end-start==5000000000,'WINDOW_MISMATCH')
    used=set()
    prev=start-1
    for i,(seq,begin,rx,wall,slot,picked) in enumerate(d['reads']):
        check(all(type(v) is int for v in (seq,begin,rx,wall,slot)) and type(picked) is bool,'CLOCK_TYPES')
        check(seq==i and prev<=begin<=rx<end and prev<rx and wall>0,'NON_MONOTONE')
        check(slot==(rx-start)//(10**9//hz) and (slot not in used)==picked,'SLOT_MISMATCH')
        if picked:used.add(slot)
        prev=rx
    check(d['slots']==len(used) and used,'NO_FRAMES')
    return used

def trial(folder,output,hz):
    source=folder/str(hz)
    d=read(source/'reads.json')
    used=check_slots(d,hz)
    files={f'{slot:04d}.jpgbox' for slot in used}
    check({x.name for x in source.glob("*.jpgbox")}==files,'PACKET_SET')
    last=None
    dup=[]
    images=[]
    times=[]
    writer=output/str(hz)
    writer.mkdir(parents=True,exist_ok=True)
    file=writer/'frames.mjpg'
    a=[]
    already=file.exists()
    stream=file.open('rb') if already else file.with_suffix('.writing').open('wb')
    with stream:
        for seq,begin,rx,wall,slot,picked in d['reads']:
            if not picked:continue
            frame,meta=read_packet(source/f'{slot:04d}.jpgbox')
            check(meta==dict(stream_id=folder.name,sequence=seq,monotonic_ns=rx,wall_ns=wall,
                 sample_sequence=slot,read_start_ns=begin,hz=hz,kind=d["kind"]),'PACKET_ID')
            check(frame[:2]==b'\xff\xd8' and frame[-2:]==b'\xff\xd9','BAD_JPEG')
            img=decode_jpeg(frame)
            check(img.shape==(1080,1920,3),'FRAME_SIZE')
            g=digest(frame)
            repeat=g==last
            if repeat:dup.append(slot)
            last=g
            pic=writer/f'{slot:04d}.jpg'
            if not pic.exists():
                ok,b=cv2.imencode('.jpg',cv2.resize(img,(960,540),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,86])
                check(ok,'PREVIEW_FAILED')
                pic.write_bytes(b.tobytes())
            loc=stream.tell()
            if already:check(stream.read(len(frame))==frame,'READBACK_CHANGED')
            else:stream.write(frame)
            images.append(dict(slot=slot,sequence=seq,monotonic_ns=rx,wall_ns=wall,begin_ns=begin,offset=loc,
                 length=len(frame),sha256=g,repeated_bytes=repeat,state=None,action=None))
            times.append(rx)
            a.append(dict(slot=slot,ms=round((rx-d['start_ns'])/1e6,3),seq=seq,read_ms=round((rx-begin)/1e6,3),
                img=pic.relative_to(OUT).as_posix(),utc=datetime.fromtimestamp(wall/1e9,timezone.utc).isoformat(timespec='milliseconds'),
                same=repeat,angle=None,sync_ms=None))
        if already:check(not stream.read(1),'TRAILING_BYTES')
    if not already:file.with_suffix('.writing').rename(file)
    index=writer/'frames.jsonl'
    content=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in images)
    if index.exists():check(index.read_text()==content,'INDEX_DRIFT')
    else:index.write_text(content)
    with file.open('rb') as f:
        restored=[json.loads(line) for line in index.read_text().splitlines()]
        check(restored==images,'INDEX_CHANGED')
        for row in restored:
            check(f.tell()==row['offset'],'OFFSET_ERROR')
            jpeg=f.read(row['length'])
            check(digest(jpeg)==row['sha256'] and decode_jpeg(jpeg).shape==(1080,1920,3),'IMAGE_CHANGED')
        check(not f.read(1),'TRAILING_BYTES')
    gaps=sorted(set(range(5*hz))-used)
    native=[r[2] for r in d['reads']]
    m_jitter=[abs((y-x)/1e6-1000/hz) for x,y in zip(times,times[1:])]
    delay=[(r[2]-r[1])/1e6 for r in d['reads']]
    wall_drift=[(r[3]-r[2])-(d['reads'][0][3]-native[0]) for r in d['reads']]
    result=dict(requested_hz=hz,duration_s=5,slot_count=5*hz,received=len(images),missed=gaps,
        missed_slot_percent=round(100*len(gaps)/(5*hz),3),selected_hz=len(images)/5,
        native_reads=len(native),native_read_hz=estimate_hz(native),selected_interval_hz=estimate_hz(times),
        read_wait_ms=pct(delay),abs_interval_jitter_ms=pct(m_jitter),
        utc_vs_monotonic_drift_ms=pct([abs(v)/1e6 for v in wall_drift]),adjacent_same_jpeg_slots=dup,
        unique_payloads=len({r['sha256'] for r in images}),sensor_capture_delay_ms=None,
        hardware_packet_loss=None,clock='WINDOWS_MONOTONIC_READ_RETURN',exposure_timestamp_verified=False,
        joint_samples=0,per_joint_new_samples=None,robot_hz=None,robot_loss=None,robot_delay_ms=None,
        paired=0,skew_ms=None,action_count=0,readback=len(restored),verified=True,
        hashes={'frames.jsonl':sha(index),'frames.mjpg':sha(file),'reads.json':sha(source/'reads.json')})
    save(writer/'readback.json',dict(**SCOPE,**result,kind=d['kind']))
    return result,a,images

def verify(folder):
    check(folder.is_dir() and not folder.is_symlink() and folder.resolve().parent==OBS and
          folder.name.startswith('win-') and folder.name[4:].replace('_','').isalnum(),'BAD_RUN')
    final=read(folder/'finished.json')
    guard(final)
    pnp=read(folder/'pnp.json') if (folder/'pnp.json').is_file() else None
    if pnp:guard(pnp)
    out=OUT/folder.name
    out.mkdir(exist_ok=True)
    info=None
    trials=[]
    ui=[]
    if (folder/'camera.json').is_file():
        info=read(folder/'camera.json')
        guard(info)
        check(info['vid_pid']=='05A3:9230' and info['device']=='CAM-001' and
             [info['driver'][k] for k in ['backend','width','height','fourcc']]==['DSHOW',1920,1080,'MJPG'],'DEVICE_MISMATCH')
        for hz in (10,20):
            if not (folder/str(hz)/'reads.json').is_file():continue
            res,rows,images=trial(folder,out,hz)
            anchor=datetime.fromisoformat(info['utc']).timestamp()
            stop=datetime.fromisoformat(final['ended_utc']).timestamp()
            check(anchor-1<=images[0]['wall_ns']/1e9<=images[-1]['wall_ns']/1e9<=stop+1,'NOT_CURRENT')
            trials.append(res)
            ui.append(dict(stat=res,frames=rows))
    proof=dict(**SCOPE,id=PROJECT,kind='CAMERA_ONLY' if trials else 'INVENTORY_ONLY',episode=folder.name,
               errors=final['errors'],pnp=pnp,cam=info,tests=trials,
               robot_connected=False,serial_status='PAUSED_RESET_RISK',feedback_hz='NOT_VERIFIED',
               per_axis_fresh='NOT_VERIFIED',arm_power='NOT_VERIFIED',robot_state_images=0,
               eligible=False,trigger="NO_ACTUATION",hardware_ready=False)
    save(out/'acceptance.json',proof)
    return proof,ui

if __name__=='__main__':
    folder=OBS/sys.argv[1]
    proof,_=verify(folder)
    print(json.dumps(proof,ensure_ascii=False,indent=2))
