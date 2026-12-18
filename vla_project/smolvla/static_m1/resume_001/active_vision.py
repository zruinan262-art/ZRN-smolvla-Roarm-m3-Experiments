"""M1 新正式前视输入。保留 001 v1 预处理，使用用户选定的新几何及独立版本。"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
VLA = HERE.parents[2]
sys.path[:0] = [str(HERE), str(VLA), str(VLA/'smolvla/offline_prep')]
from inventory import ACTIVE_XYWH, ROI_SHA
from m3s.camera.roi import load_roi
from m3s.camera.fast_track_002.jpeg_transport import read_packet, decode_jpeg
import protocol

CURRENT = Path('/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/roi.json')


def active_profile():
    current = load_roi(CURRENT)
    protocol.require(protocol.sha(CURRENT)==ROI_SHA and current.xywh==ACTIVE_XYWH and
                     current.source_size==(1920,1080), 'M1_ROI_CHANGED')
    spec = dict(protocol.CFG, schema='m3s.s.front.v3', roi_xywh=list(current.xywh))
    spec_bytes = json.dumps(spec, sort_keys=True, separators=(',', ':')).encode()
    meta = dict(version=spec['schema'], roi_sha256=ROI_SHA, xywh=list(current.xywh),
                source_size=list(current.source_size), profile=spec,
                canonical_profile_sha256=hashlib.sha256(spec_bytes).hexdigest(),
                rotation=0, color='RGB', source='CAM-001', training_eligible=False)
    return current, meta


def image_input(payload):
    """供下一次采集使用。调用者不能从界面传入其他裁剪参数。"""
    roi, _ = active_profile()
    return protocol._rgb_with_roi(payload, roi)


def verify(run, session):
    from review import save_once, read, guard, sha, BASE
    protocol.require(run.resolve().parent==session.resolve().parent==BASE, 'UNEXPECTED_PROJECT')
    test = read(run/'readback.json')
    old = protocol.verified_roi()
    active, spec = active_profile()
    camera = read(session/'camera1.json')
    guard(camera)
    protocol.require(test['roi_sha256']==protocol.sha(protocol.ROI_FILE)==sha(BASE/'checks/roi-at-capture.json')
                     and test['roi']==list(old.xywh) and camera['roi_sha256']==spec['roi_sha256']
                     and camera['identity_hash']==test['sha256'] and camera['roi_xywh']==spec['xywh'],
                     'PROVENANCE')
    x, y, w, h = active.xywh
    extra = old.xywh[0]-x
    protocol.require(extra==240 and x+w==1888 and old.xywh[1]==y and old.xywh[3]==h, 'EDGES')
    import csv
    table = (run/'timestamps.csv')
    protocol.require(sha(table)==test['checksums']['timestamps.csv'], 'INDEX_DRIFT')
    rows = list(csv.DictReader(table.read_text().splitlines()))
    values, hashes = [], []
    for r in rows:
        slot = int(r['slot'])
        data, meta = read_packet(run/'10'/f'{slot:04d}.jpgbox')
        protocol.require(meta['monotonic_ns']==int(r['mono_ns']) and meta['sample_sequence']==slot and
                         hashlib.sha256(data).hexdigest()==r['sha256'], 'BAD_PACKET')
        frame = decode_jpeg(data)
        crop = active.apply(frame)
        protocol.require(crop.shape==(h,w,3), 'CROP_SIZE')
        protocol.require(np.array_equal(crop[:,extra:], old.apply(frame)), 'OLD_PIXELS_CHANGED')
        normalized = protocol._rgb_with_roi(data, active)
        protocol.require(normalized.shape==(256,256,3), 'MODEL_INPUT_SIZE')
        hashes.append(hashlib.sha256(normalized.tobytes()).hexdigest())
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        values.append(float(gray.mean()))
        if slot==50:
            ok, png = cv2.imencode('.png', crop)
            protocol.require(ok,'PNG')
            save_once(session/f'roi-{extra}.png', png.tobytes())
    protocol.require(len(values)==test['valid'] and len(set(hashes))==len(values), 'NUMBER_OF_IMAGES')
    proof = dict(**spec, source_readback=sha(run/'readback.json'), source_session=run.name,
            sample_slot=50, sample_sha256=sha(session/f'roi-{extra}.png'), archival_roi=list(old.xywh),
            archival_roi_sha256=test['roi_sha256'], additional_columns=extra, compared=len(hashes),
            unchanged_overlap=True, input_256x256_unique=len(set(hashes)),
            offline_derived_luma=round(float(np.mean(values)),4), acquisition_count=0,
            timestamps_rewritten=False, recalibrated=False, kind='REPROCESS_EXISTING_IMAGES')
    save_once(session/'active-profile.json', (json.dumps(proof,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in proof.items() if k!='profile'}))


if __name__ == '__main__':
    from review import BASE
    verify(BASE/sys.argv[1],BASE/sys.argv[2])
