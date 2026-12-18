"""Independent, read-only review of the two Windows static camera tests."""
from pathlib import Path
import json,sys,hashlib,struct,statistics
import numpy as np, cv2
from static_read import BASE,read,sha,save,check
cv2.setNumThreads(2)
names=['win-as30ef9s','win-u098kiam']
out=BASE/'report'
def verify(name):
    dg=BASE/'observations'/name
    rev=out/name
    status=read(rev/'acceptance.json')
    assert status['episode']==name and not status['training_eligible'] and not status['robot_connected'] and status['action_targets']==0
    assert read(dg/'finished.json')['errors']=={} and read(dg/'pnp.json')==status['pnp']
    assert status['serial_opens']==status['bytes_to_arm']==0 and status['cam']==read(dg/'camera.json')
    cp=[x for x in status['pnp']['present'] if x['verified']]
    assert len(cp)==1 and cp[0]['com']=='COM4' and cp[0]['matches_previous_cp210x'] and cp[0]['silabser_map']
    assert any(a['vid_pid']=='05A3:9230' and a['service']=='usbvideo' and a['status']=='OK' and a['code']==0 for a in status['pnp']['present'])
    results=[]
    for hz in (10,20):
        stats=next(t for t in status['tests'] if t['requested_hz']==hz)
        raw=dg/str(hz);folder=rev/str(hz)
        for k,h in stats['hashes'].items():
            assert sha((raw if k=='reads.json' else folder)/k)==h
        capture=read(raw/'reads.json')
        reads=capture['reads'];t0=capture['start_ns']
        slots={}
        for seq,beg,end,wall,slot,taken in reads:
            assert 0<=beg-t0<=end-t0<5_000_000_000
            assert slot==(end-t0)*hz//1_000_000_000 and taken==(slot not in slots)
            if taken:slots[slot]=(seq,beg,end,wall)
        entries=[json.loads(r) for r in (folder/'frames.jsonl').read_text().splitlines()]
        gaps=[i for i in range(5*hz) if i not in slots]
        assert stats['missed']==gaps and len(slots)==stats['received']==stats['readback']==len(entries) and [i['slot'] for i in entries]==list(slots)
        times=[r[2] for r in reads]
        assert all(b>a for a,b in zip(times,times[1:]))
        detail=[]
        for slot in gaps:
            start=t0+slot*(10**9//hz)
            prev=next(x for x in reversed(reads) if x[2]<start)
            post=next(x for x in reads if x[2]>=start)
            detail.append(dict(slot_0=slot,slot_display=slot+1,window_start_ms=(start-t0)/1e6,window_end_ms=(start-t0)/1e6+1000/hz,
                 previous_return_ms=round((prev[2]-t0)/1e6,4),next_return_ms=round((post[2]-t0)/1e6,4),
                 native_gap_ms=round((post[2]-prev[2])/1e6,4),wait_ms=round((post[2]-post[1])/1e6,4),
                 between_calls_ms=round((post[1]-prev[2])/1e6,4)))
        with (folder/'frames.mjpg').open('rb') as stream:
            for row in entries:
                k=row['slot']
                assert (row['sequence'],row['begin_ns'],row['monotonic_ns'],row['wall_ns'])==slots[k]
                assert row['action'] is None and row['state'] is None
                packet=(raw/f'{k:04d}.jpgbox').read_bytes()
                size=struct.unpack('!I',packet[:4])[0];meta=json.loads(packet[4:4+size])
                assert meta['stream_id']==name and meta['monotonic_ns']==row['monotonic_ns'] and meta['sample_sequence']==k
                assert stream.tell()==row['offset']
                img=stream.read(row['length'])
                assert img==packet[size+4:] and hashlib.sha256(img).hexdigest()==row['sha256']
                bgr=cv2.imdecode(np.frombuffer(img,dtype=np.uint8),cv2.IMREAD_COLOR)
                assert bgr is not None and bgr.shape==(1080,1920,3)
                assert (folder/f'{k:04d}.jpg').is_file()
            assert not stream.read(1)
        assert len(set(r['sha256'] for r in entries))==len(entries)
        selected=np.diff([r['monotonic_ns'] for r in entries])/1e6
        maxGridDelta=np.abs(selected-1000/hz)
        observed=dict(episode=name,rate=hz,verified_frames=len(entries),slots=hz*5,windows_missing=detail,native_count=len(times),
            native_hz=stats['native_read_hz'],selected_hz=len(entries)/5,host_read_p95_ms=stats['read_wait_ms']['p95'],
            jitter_p95_ms=round(float(np.percentile(maxGridDelta,95)),4),
            max_selected_gap_ms=round(float(max(selected)),4),max_native_gap_ms=round(float(max(np.diff(times)))/1e6,4),
            windows_missing_percent=stats['missed_slot_percent'],fresh_servo_samples=None,hardware_loss=None,hardware_delay=None,sync=None)
        print(name,hz,len(entries),detail,flush=True)
        results.append(observed)
    return results
if __name__=='__main__':
    tests=[r for n in names for r in verify(n)]
    result=dict(phase="M3S-SMOL-TRAIN-002.7-M1",windows=names,scope="STATIC_CAMERA_ONLY",
        serial_opens=0,arm_tx=0,joint_frames=0,training_eligible=False,tests=tests,
        verified_jpegs=sum(t['verified_frames'] for t in tests))
    save(out/'review.json',result)
    print("VERIFIED",result['verified_jpegs'])
