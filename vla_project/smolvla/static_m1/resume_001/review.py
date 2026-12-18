"""在 WSL 独立回读本次 Windows 10 秒实拍。拒绝错位、坏帧、缺元数据或混入动作。"""
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
VLA = HERE.parents[2]
sys.path[:0] = [str(VLA), str(HERE.parent), str(VLA / 'smolvla/offline_prep')]
from static_read import guard, read, check, digest, pct, estimate_hz, sha
from protocol import verified_roi, rgb, processor
from m3s.camera.fast_track_002.jpeg_transport import read_packet, decode_jpeg

BASE = Path('/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z')
CHECK = BASE / 'checks'
PERIOD = 100_000_000


def decode_window(run):
    info = read(run / '10/reads.json')
    guard(info)
    start, end = info['start_ns'], info['end_ns']
    check(info['hz'] == 10 and end-start == 100*PERIOD and info['after_window_ns'] >= end, 'WINDOW')
    candidates = defaultdict(list)
    prior, first = start-1, info['reads'][0][0]
    for n, row in enumerate(info['reads']):
        seq, before, t, wall, slot, keep = row
        check(all(type(v) is int for v in row[:5]) and type(keep) is bool, 'TYPES')
        check(seq == first+n and prior < t < end and before <= t and (n == 0 or prior <= before)
              and t >= start and wall > 0 and slot == (t-start)//PERIOD, 'CLOCK')
        candidates[slot].append(row)
        prior = t
    source = run / '10'
    check({f.name for f in source.iterdir()} == {'reads.json'} | {f'{i:04}.jpgbox' for i in candidates}, 'FILES')
    check(len(candidates) == info['slots'], 'SLOT_COUNT')
    x, y, w, h = verified_roi().xywh
    rows = []
    for slot, group in sorted(candidates.items()):
        center = start+slot*PERIOD+PERIOD//2
        chosen = min(group, key=lambda r: abs(r[2]-center))
        check([r for r in group if r[5]] == [chosen], 'NOT_NEAREST')
        seq, before, t, wall, _, _ = chosen
        payload, meta = read_packet(source / f'{slot:04}.jpgbox')
        check(meta == dict(stream_id=run.name, sequence=seq, monotonic_ns=t, wall_ns=wall, sample_sequence=slot,
                          read_start_ns=before, hz=10, kind=info['kind']), 'PACKET_META')
        check(payload.startswith(b'\xff\xd8') and payload.endswith(b'\xff\xd9'), 'JPEG')
        image = decode_jpeg(payload)
        check(image.shape == (1080,1920,3), 'SHAPE')
        crop = image[y:y+h,x:x+w]
        check(crop.shape == (1055,1088,3) and rgb(payload).shape == (256,256,3), 'ROI')
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        luma = gray[y:y+h,x:x+w]
        utc = datetime.fromtimestamp(wall/1e9, timezone.utc).isoformat(timespec='microseconds')
        row = dict(slot=slot, source_seq=seq, mono_ns=t, wall_ns=wall, utc=utc,
                   relative_ms=round((t-start)/1e6, 6), center_error_ms=round((t-center)/1e6, 6),
                   interval_ms=None if not rows else round((t-rows[-1]['mono_ns'])/1e6, 6),
                   full_luma=round(float(gray.mean()), 3), roi_luma=round(float(luma.mean()), 3),
                   roi_std=round(float(luma.std()), 3), bytes=len(payload), sha256=digest(payload))
        rows.append(row)
    return info, rows


def save_once(path, data):
    if path.exists():
        check(path.read_bytes() == data, 'EXISTING_RESULT_CHANGED')
    else:
        with path.open('xb') as f:
            f.write(data)


def verify(run):
    check(run.resolve().parent == BASE and run.name.startswith('cam-') and not run.is_symlink(), 'RUN_PATH')
    inv = read(CHECK / 'inventory.json')
    check(sha(CHECK/'request.json') == inv['wsl_request_sha256'], 'EXCHANGE')
    events = [json.loads(line) for line in (run/'events.jsonl').read_text().splitlines()]
    names = [e['event'] for e in events]
    expected = ['START','OPEN_REQUEST','OPEN_OK','PREVIEW_READY','TEST_BEGIN','TEST_SAVED',
                'RELEASED','OPEN_REQUEST','OPEN_OK','RESTART_VERIFIED']
    check(names[:len(expected)] == expected and all(a['ns']<b['ns'] for a,b in zip(events,events[1:])), 'EVENTS')
    check(events[6]['number'] == 1 and events[7]['number'] == 2, 'REOPEN_ORDER')
    profile = processor()
    for i in (1,2):
        cam = read(run/f'camera{i}.json')
        guard(cam)
        mode = cam['driver']
        check(cam['identity_hash'] == inv['cam']['sha256'] and cam['vid_pid']=='05A3:9230' and
              cam['roi_sha256'] == profile['roi_sha256'] and cam['roi_xywh'] == profile['xywh'] and
              [mode[k] for k in ('width','height','backend','fourcc')]==[1920,1080,'DSHOW','MJPG'], 'CAM_OR_ROI')
    data, rows = decode_window(run)
    check(data['start_ns']==events[4]['start_ns'] and data['end_ns']==events[4]['end_ns'] and
          len(rows)==events[5]['slots'] and len(data['reads'])==events[5]['reads'], 'WINDOW_INTEGRITY')
    rst = read(run/'restart.json')
    guard(rst)
    after = rst['reads']
    check(len(after)>=65 and rst['new_display_acks']>=5 and rst['displayed_source_seq']>rst['before_seq']
          and after[0][2] > data['after_window_ns'] and rst['before_seq']>data['reads'][-1][0]
          and all(r[0]==rst['before_seq']+i+1 and r[1]<=r[2] and
                  (i==0 or after[i-1][2]<r[2]) for i,r in enumerate(after)), 'RESTART')
    times = [r['mono_ns'] for r in rows]
    native = [r[2] for r in data['reads']]
    gaps = [r['interval_ms'] for r in rows[1:]]
    delta = [abs(r['center_error_ms']) for r in rows]
    latest = [r[2] for r in after]
    offset = [r['wall_ns']-r['mono_ns'] for r in rows]
    unique = len({r['sha256'] for r in rows})
    missing = sorted(set(range(100)) - {r['slot'] for r in rows})
    check(len(times) > 1 and unique == len(rows), 'DUPLICATE_OR_EMPTY')
    # 保留每个样本的时间与摘要，完整图像仍在 jpgbox 中，不复制整套相片。
    import io
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    save_once(run/'timestamps.csv', out.getvalue().encode('utf8'))
    mid = rows[len(rows)//2]['slot']
    jpeg, _ = read_packet(run/'10'/f'{mid:04}.jpgbox')
    save_once(run/'sample.jpg', jpeg)
    x,y,w,h = profile['xywh']
    ok, photo = cv2.imencode('.png', decode_jpeg(jpeg)[y:y+h,x:x+w])
    check(ok, 'CROP')
    save_once(run/'sample-roi.png', photo.tobytes())
    result = dict(kind='REAL_STATIC_CAMERA', run=run.name, device=cam['device'], driver=mode,
        sha256=cam['identity_hash'], roi=profile['xywh'], roi_sha256=profile['roi_sha256'],
        duration_s=10, actual_reads=len(native), raw_fps=estimate_hz(native), reads_per_s=len(native)/10,
        raw_interval_ms=pct(np.diff(native)/1e6), selected_fps=len(rows)/10,
        selected_interval_fps=estimate_hz(times), valid=len(rows), unique=unique, missed_slots=missing,
        missed_pct=len(missing), hardware_packet_loss=None, exposure_time=None, clock=cam['clock'],
        first=rows[0]['utc'], last=rows[-1]['utc'], wall_minus_monotonic_range_ms=(max(offset)-min(offset))/1e6,
        interval_ms=pct(gaps), mean_ms=round(float(np.mean(gaps)),4),
        abs_interval_error_ms=pct([abs(gap-100) for gap in gaps]), center_offset_ms=pct(delta),
        outside_15ms=[r['slot'] for r in rows if abs(r['center_error_ms'])>15],
        luma={k:round(float(np.mean([r[k] for r in rows])),4) for k in ('full_luma','roi_luma','roi_std')},
        releases_before_restart=1, restart_reads=len(after), restart_hz=estimate_hz(latest),
        restart_display_acks=rst['new_display_acks'], restart_gap_s=round((latest[0]-events[6]['ns'])/1e9,4),
        scope=dict(serial_opens=0, bytes_to_arm=0, paired=0, action_labels=0, training_eligible=False,
                   per_axis_fresh=None, joint_hz=None, actual_sync_ms=None, action_adapter='LOCKED'),
        checksums={f:sha(run/f) for f in ('timestamps.csv','10/reads.json','restart.json',
                   'camera1.json','camera2.json','sample.jpg','sample-roi.png')})
    save_once(run/'readback.json', (json.dumps(result, indent=2, allow_nan=False)+'\n').encode())
    return result


if __name__ == '__main__':
    print(json.dumps(verify(BASE/sys.argv[1]), indent=2))
