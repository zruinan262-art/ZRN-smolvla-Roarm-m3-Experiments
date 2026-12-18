"""CAM-DATA-001 numbered JPEG + metadata bundles and integrity verification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import cv2
import numpy as np

CAM = Path('/mnt/f/VLA_Resources/Camera/CAM-001')
ROOT = CAM/'Outputs/CAM-FAST-TRACK-003'
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'fast_track_002'))
from jpeg_transport import read_packet


def validate_metadata(meta):
    for key in ('sequence', 'monotonic_ns', 'wall_ns'):
        if type(meta.get(key)) is not int or meta[key] < 0:
            raise ValueError(f'invalid source {key}')
    if not isinstance(meta.get('stream_id'), str) or not meta['stream_id']:
        raise ValueError('missing stream id')
    sample = meta.get('sample_sequence')
    if sample is not None and (type(sample) is not int or sample < 1):
        raise ValueError('invalid sample sequence')


class Capture:
    def __init__(self, root, purpose):
        root = root.resolve()
        if not root.is_relative_to(CAM):
            raise ValueError('capture must be stored under CAM-001 on F:')
        root.mkdir(parents=True, exist_ok=True)
        self.path = Path(tempfile.mkdtemp(prefix=f'{purpose}.', dir=root))
        self.count = 0
        self.last = {}
        (self.path/'session.json').write_text(json.dumps(dict(
            camera='CAM-001', provenance='REAL_CAMERA', purpose=purpose,
            image_codec='JPEG', state_data='ABSENT', clock_domain='WINDOWS_MONOTONIC',
            index_origin=1), indent=2), encoding='utf-8')

    def save(self, jpeg, meta, shape, processing=None):
        validate_metadata(meta)
        identity = meta['stream_id']
        previous = self.last.get(identity)
        if previous and (meta['sequence'] <= previous[0] or meta['monotonic_ns'] <= previous[1]):
            raise ValueError('duplicate or out-of-order source frame')
        if len(shape) != 3 or shape[2] != 3 or min(shape[:2]) < 1:
            raise ValueError('expected a nonempty BGR frame')
        height, width = shape[:2]
        index = self.count+1
        temporary = Path(tempfile.mkdtemp(prefix='.writing-', dir=self.path))
        record = dict(index=index, frame=meta, width=width, height=height, byte_count=len(jpeg),
                      sha256=hashlib.sha256(jpeg).hexdigest())
        record.update(processing or dict(image_processing_mode='raw', preview_processing_mode=None,
                                         calibration_version=None, calibration_resolution=None,
                                         calibration_sha256={}))
        (temporary/'frame.jpg').write_bytes(jpeg)
        (temporary/'metadata.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
        temporary.rename(self.path/f'{index:06d}')
        self.last[identity] = meta['sequence'], meta['monotonic_ns']
        self.count = index
        return index


def integrity(path):
    session = json.loads((path/'session.json').read_text())
    if (session.get('camera'), session.get('provenance'), session.get('clock_domain'),
            session.get('state_data')) != ('CAM-001', 'REAL_CAMERA', 'WINDOWS_MONOTONIC', 'ABSENT'):
        raise ValueError('unexpected session metadata')
    errors, last = [], {}
    groups = sorted(path.iterdir())
    ids = [entry for entry in groups if entry.name.isascii() and entry.name.isdecimal()]
    errors.extend(f'uncommitted bundle {p.name}' for p in groups if p.name.startswith('.writing-'))
    if not ids:
        errors.append('no committed images')
    for index, entry in enumerate(ids, 1):
        try:
            jpeg = (entry/'frame.jpg').read_bytes()
            record = json.loads((entry/'metadata.json').read_text())
            if entry.name != f'{index:06d}' or record['index'] != index:
                raise ValueError('non-contiguous bundle numbering')
            if len(jpeg) != record['byte_count'] or hashlib.sha256(jpeg).hexdigest() != record['sha256']:
                raise ValueError('JPEG hash or byte count mismatch')
            frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
            if frame is None or frame.shape != (record['height'], record['width'], 3):
                raise ValueError('invalid image or dimensions')
            if 'image_processing_mode' in record:
                if record['image_processing_mode'] != 'raw':
                    raise ValueError('capture bundle must contain original pixels')
                mode = record['preview_processing_mode']
                versions = record['calibration_sha256']
                if mode not in (None, 'raw', 'pinhole', 'fisheye') or not isinstance(versions, dict):
                    raise ValueError('invalid processing metadata')
                if (versions and (record['calibration_resolution'] != [1280, 720] or
                                  not record['calibration_version']) or
                        mode in ('pinhole', 'fisheye') and mode not in versions):
                    raise ValueError('missing calibration for preview mode')
            if 'preview_roi' in record:
                roi = record['preview_roi']
                x, y, w, h = roi['xywh']
                if (roi['pixel_space'] != 'raw' or roi['source_resolution'] != [record['width'], record['height']] or
                        roi['cropped_resolution'] != [w, h] or any(type(v) is not int for v in (x, y, w, h)) or
                        min(x, y) < 0 or min(w, h) < 1 or x+w > record['width'] or y+h > record['height']):
                    raise ValueError('invalid ROI metadata')
            meta = record['frame']
            validate_metadata(meta)
            prior = last.get(meta['stream_id'])
            if prior and (meta['sequence'] <= prior[0] or meta['monotonic_ns'] <= prior[1]):
                raise ValueError('duplicate or out-of-order source frame')
            last[meta['stream_id']] = meta['sequence'], meta['monotonic_ns']
        except (OSError, ValueError, KeyError, TypeError, cv2.error) as error:
            errors.append(f'{entry.name}: {error}')
    return dict(session=str(path), committed=len(ids), valid=not errors, errors=errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('verify')
    check.add_argument('session', type=Path)
    ingest = sub.add_parser('import')
    ingest.add_argument('packets', type=Path)
    ingest.add_argument('--first', type=int, default=1)
    ingest.add_argument('--limit', type=int)
    args = parser.parse_args()
    if args.command == 'verify':
        report = integrity(args.session)
    else:
        packets = sorted(args.packets.glob('*.jpgbox'))
        if args.first < 1 or args.limit is not None and args.limit < 1:
            parser.error('first and limit must be positive')
        start = args.first-1
        selected = packets[start:] if args.limit is None else packets[start:start+args.limit]
        if not selected or not args.packets.resolve().is_relative_to(CAM):
            parser.error('choose existing real CAM-001 capture packets on F:')
        capture = Capture(ROOT, 'import')
        print(capture.path, flush=True)
        for packet in selected:
            jpeg, meta = read_packet(packet)
            frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                raise ValueError(f'unreadable JPEG: {packet}')
            capture.save(jpeg, meta, frame.shape)
        report = integrity(capture.path)
        (capture.path/'integrity.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0 if report['valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
