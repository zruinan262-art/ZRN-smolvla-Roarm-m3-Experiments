"""Recorded same-color/occlusion comparison and smoke checks for both data tools."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

from capture_store import Capture, ROOT, integrity
from state_sync import ImageEvent, RobotState, synchronize
from tracking import Tracker
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'fast_track_002'))
from jpeg_transport import decode_jpeg, read_packet
from vision import OUTPUT, Tracker as Baseline, detect, render

# Manual centers in individually reviewed 185 x 104 thumbnails. L/R are physical identities.
REAL = {
    1220: ((76,72),(157,69)), 1240: ((62,68),(143,52)),
    1260: ((74,72),(156,51)), 1280: ((64,56),(147,58)),
    1300: ((71,75),(151,77)), 1320: ((69,76),(147,77)),
    1340: ((67,78),(145,80)), 1360: ((63,84),(141,84)),
    1380: ((62,80),(131,81)), 1400: ((64,81),(127,76)),
    1420: ((64,79),(115,73)), 1440: ((65,77),(109,74)),
    1460: ((63,72),(96,66)), 1480: ((63,75),(98,74)),
    1500: ((60,77),(93,74)), 1520: ((74,78),(115,70)),
    1540: ((74,78),(127,73)), 1560: ((72,81),(141,71)),
    1580: ((70,77),(156,64)), 1600: ((74,82),(162,63)),
    1620: ((74,76),(166,60)), 1640: ((72,88),None),
    1660: ((76,90),None), 1680: ((74,87),None),
    1700: ((73,79),(160,65)), 1720: ((75,76),(159,65)),
    1740: ((72,79),(151,65)), 1760: ((75,82),(132,69)),
    1780: ((80,86),(125,80)), 1800: ((75,88),(122,82)),
}


def synthetic():
    for index in range(125):
        frame = np.full((480,640,3), 90, np.uint8)
        y = 252
        moving = 420-5*min(index,26)+5*max(0,min(index-26,26))
        centers = [(225,y), (moving,y) if not 60 <= index < 82 else None]
        for center in centers:
            if center is not None:
                x,y = center
                cv2.rectangle(frame,(x-24,y-42),(x+24,y+42),(24,23,238),-1)
        yield index, index/20, frame, centers


def real(folder):
    for index in range(min(REAL),max(REAL)+1):
        jpeg, meta = read_packet(folder/f'{index:06d}.jpgbox')
        image = decode_jpeg(jpeg)
        centers = REAL.get(index)
        if centers:
            centers = [[x*1280/185,y*720/104] if item else None
                       for item in centers for x,y in [item or (0,0)]]
        yield index, meta['monotonic_ns']/1e9, image, centers


def compare(frames, limits, radius, output=None, min_area=.005):
    trackers = {'baseline': Baseline(), 'optimized': Tracker()}
    reports = {name: dict(frames=0, annotations=0, targets=0, misses=0,
                          false_positives=0,id_switches=0,timeline=[]) for name in trackers}
    last = {name: {} for name in trackers}
    for index, timestamp, image, truth in frames:
        rows = detect(image, {'red': limits['red']}, image.shape[0]*image.shape[1]*min_area)
        for name, tracker in trackers.items():
            tracked = tracker.update([row.copy() for row in rows], timestamp, image.shape)
            report = reports[name]
            report['frames'] += 1
            if truth is None:
                continue
            marked = [(i,np.asarray(center)) for i,center in enumerate(truth) if center is not None]
            cost = np.empty((len(marked),len(tracked)))
            for i,(_, center) in enumerate(marked):
                for j,row in enumerate(tracked):
                    dist = np.linalg.norm(center-row['center'])
                    cost[i,j] = dist if dist <= radius else 1e6
            matched = {}
            for a,b in zip(*linear_sum_assignment(cost)):
                if cost[a,b] < 1e6:
                    matched[marked[a][0]] = tracked[b]['id']
            report['annotations'] += 1
            report['targets'] += len(marked)
            report['misses'] += len(marked)-len(matched)
            report['false_positives'] += len(tracked)-len(matched)
            for key,value in matched.items():
                if value is not None:
                    if key in last[name] and value != last[name][key]:
                        report['id_switches'] += 1
                    last[name][key] = value
            report['timeline'].append(dict(frame=index, ids=matched, visible=[i for i,_ in marked]))
            if output and name == 'optimized' and index in (1220,1500,1660,1700,1800):
                if not cv2.imwrite(str(output/f'real-{index}-tracking.jpg'),render(image,tracked,20)):
                    raise OSError('failed to save tracking evidence')
    return reports


def merge_check():
    tracker = Tracker()
    def item(center, bbox, area):
        return dict(color='red', center=np.asarray(center, float), bbox=bbox, area=area)
    before = tracker.update([item((210,240),(180,200,60,80),4500),
                             item((275,240),(245,200,60,80),4500)],0.,(480,640,3))
    merged = tracker.update([item((241,240),(180,200,125,80),8500)],.10,(480,640,3))
    after = tracker.update([item((212,240),(182,200,60,80),4500),
                            item((273,240),(243,200,60,80),4500)],.30,(480,640,3))
    initial_ids = [r['id'] for r in before]
    final_ids = [r['id'] for r in after]
    assert merged[0]['id'] is None and initial_ids == final_ids
    return dict(provenance='SYNTHETIC_CONTOURS', before=initial_ids,
                merged=merged[0]['id'], after=final_ids)


def sync_check():
    domain = 'SYNTHETIC_CLOCK_001'
    names = ('joint_1','joint_2')
    images = [ImageEvent(i, time, domain, 'SYNTHETIC_IMAGE_EVENT')
              for i,time in enumerate((0,50_000_000,100_000_000,150_000_000,250_000_000))]
    states = [RobotState(time, domain, 'SYNTHETIC_STATE',(i*.1,-i*.1))
              for i,time in enumerate((2_000_000,45_000_000,55_000_000,103_000_000,170_000_000))]
    pairs = synchronize(images,states,names,10_000_000)
    assert [p.reason for p in pairs] == ['MATCHED']*3+['OUTSIDE_TOLERANCE']*2
    assert [p.delta_ns for p in pairs[:3]] == [2_000_000,-5_000_000,3_000_000]
    assert synchronize(images,[],names,10_000_000)[0].reason == 'NO_STATE'
    rejected = []
    for reason, event, data in [
        ('mixed provenance', [ImageEvent(0,0,domain,'REAL_CAMERA')],states),
        ('mixed clocks', [ImageEvent(0,0,'OTHER','SYNTHETIC_IMAGE_EVENT')],states),
        ('unordered timestamps', images, list(reversed(states))),
        ('wrong joint dimension', images,[RobotState(0,domain,'SYNTHETIC_STATE',(1.,))]),
    ]:
        try:
            synchronize(event,data,names,10_000_000)
        except ValueError:
            rejected.append(reason)
        else:
            raise AssertionError(reason)
    return dict(provenance='SYNTHETIC_TIMESTAMPS_AND_STATE_ONLY', test_tolerance_ns=10_000_000,
                joint_names=list(names), pairs=[asdict(p) for p in pairs], rejected=rejected)


def data_check(folder, output):
    capture = Capture(output,'camera-bundle-check')
    samples = [folder/f'{i:06d}.jpgbox' for i in range(1220,1240)]
    for path in samples:
        jpeg, meta = read_packet(path)
        capture.save(jpeg,meta,decode_jpeg(jpeg).shape)
    good = integrity(capture.path)
    assert good['valid'] and good['committed'] == len(samples)
    try:
        capture.save(jpeg,meta,(720,1280,3))
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate should be rejected')
    # Preserve the accepted dataset. Check corruption on an isolated copy of one real frame.
    broken = Capture(output,'integrity-negative-fixture')
    broken.save(jpeg,meta,(720,1280,3))
    with (broken.path/'000001/frame.jpg').open('ab') as stream:
        stream.write(b'INTEGRITY_TEST')
    bad = integrity(broken.path)
    assert not bad['valid'] and 'hash' in bad['errors'][0]
    return dict(accepted=good, rejected_corruption=bad, duplicate_rejected=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    args = parser.parse_args()
    cv2.setNumThreads(2)
    config = json.loads((OUTPUT/'hsv.json').read_text())
    if args.output:
        if not args.output.resolve().is_relative_to(ROOT.resolve()):
            parser.error('results must be saved inside CAM-FAST-TRACK-003 on F:')
        args.output.mkdir()
    tuned = dict(config, red=[162,10,105,255,35,255])
    cases = dict(real_original_thresholds=compare(real(args.source),config,115),
                 real_tuned_thresholds=compare(real(args.source),tuned,115,args.output,min_area=.0035),
                 synthetic=compare(synthetic(),tuned,43,min_area=.002))
    summary = {case:{name:{k:v for k,v in result.items() if k!='timeline'}
                     for name,result in reports.items()} for case,reports in cases.items()}
    print(json.dumps(summary,indent=2), flush=True)
    if args.output:
        cases['merge_check'] = merge_check()
        cases['cam_data_001'] = data_check(args.source,args.output)
        cases['cam_data_002'] = sync_check()
        (args.output/'verification.json').write_text(json.dumps(cases,indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
