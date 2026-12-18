"""仅回读已封存虚拟串口字节、模型和故障样本。这里没有物理设备构造器。"""
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
VLA = HERE.parents[2]
sys.path[:0] = [str(HERE),str(HERE.parent),str(VLA/'smolvla/teach_mock'),
                str(VLA),str(VLA/'smolvla/offline_prep'),str(VLA/'smolvla/scripts')]
from observations import PassiveWindow
from test_rx import Fake
import camera_mock as model
from m2 import RAW, records, read, sha
from serial_audit import observation
from sampling import simulate, evaluate_feedback
from inventory import read_preview_roi, ROI_SHA
from desk import render
from m3s.camera.fast_track_003.state_sync import ImageEvent, RobotState, synchronize

OUT = Path('/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/checks')
ROOT = Path('/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003')
SAMPLE = (RAW/'pty-async-10/response.bin').read_bytes().splitlines()[0] + b'\n'


def replay(hz):
    folder = RAW / f'pty-async-{hz}'
    for name, expected in read(folder/'COMMITTED.json').items():
        if sha(folder/name) != expected:
            raise ValueError('SOURCE_DRIFT')
    source = (folder/'response.bin').read_bytes()
    stream = PassiveWindow(hz)
    for c in records(folder/'chunks.jsonl'):
        if c['kind']!='SYNTHETIC_TEST':
            raise ValueError('SOURCE')
        start = c['offset']
        stream.feed(source[start:start+c['length']], c['host_rx_ns'])
    return stream


def synthetic(hz):
    stream = replay(hz)
    received = records(RAW/f'pty-async-{hz}/received.jsonl')
    n = {10:100,20:526}[hz]
    assert len(stream.rows)==len(received)==n
    for a,b in zip(stream.rows, received):
        assert a['rx_ns']==b['host_rx_ns'] and a['wire_rad']==b['wire'] and a['q']==b['angles']
        assert a['fresh'] is None and not a['training_eligible'] and a['action'] is None
    image_times = [r['rx_ns']+6_000_000 for r in stream.rows]
    diag = stream.arrivals(image_times)
    assert all(p['rx_index']==i and p['arrival_ms']==6 and p['sync_ms'] is None and not p['verified']
               for i,p in enumerate(diag))
    # 复用 CAM-DATA-002 并独立复算，不从真实相机借图与虚拟关节混配。
    synthetic_images = [ImageEvent(i,t,'MOCK_HOST','SYNTHETIC_IMAGE_EVENT') for i,t in enumerate(image_times)]
    states = [RobotState(r['rx_ns'],'MOCK_HOST','SYNTHETIC_STATE',tuple(r['q'])) for r in stream.rows]
    other = synchronize(synthetic_images, states, tuple('bsetrg'), stream.period//2)
    assert all(p.state==s and p.delta_ns==-6_000_000 for p,s in zip(other,states))
    # 真实 T1051 如同这里的无逐轴证据组，不能凭收包时间通过同步验收。
    data,anchors,count=simulate('USB_SERIAL',hz)
    valid = evaluate_feedback(data,anchors,hz,count)
    unproved = evaluate_feedback([dict(r,axis_ok=None,axis_seq=None,axis_ns=None) for r in data],
                                 anchors,hz,count)
    assert valid['uniform_usable'] and unproved['fresh_frames']==0
    assert unproved['rejected']=={'NO_AXIS_PROOF':count}
    return dict(**stream.summary(), simulated_pairs=len(other), synthetic_positive=valid['fresh_frames'],
                missing_proof_rejected=count, real_tests=0, kind='SYNTHETIC_TEST')


class Checks(unittest.TestCase):
    def test_archives(self):
        for hz in (10,20):
            with self.subTest(hz=hz):
                self.assertAlmostEqual(synthetic(hz)['rx_hz'],hz,places=2)

    def test_faults(self):
        for line, reason in [(b'rst:0xc', 'BOOT_SIGNATURE'),(b'Servo ID:16 status: failed.\n','SERVO_COMM_FAILURE'),
            (b'Servo ID:17 status: failed.\n','SERVO_COMM_FAILURE'),(b'Servo overcurrent detected.', 'ALARM'),
            (b'Servo temperature is too high.', 'ALARM'),(b'Low operating voltage detected.', 'VOLTAGE_ALARM'),
            (b'Servo input voltage is too high.', 'VOLTAGE_ALARM'),(b'{"T":1051,"T":1051}\n','DUPLICATE_JSON_KEY'),
            (b'{"T":1051}\n','MALFORMED_T1051'),(b'123'*720,'LINE_TOO_LONG')]:
            with self.subTest(reason=reason):
                fake=Fake(line[:4],line[4:])
                obs=PassiveWindow()
                fake.read=obs.reader(fake.read,lambda:fake.time+1)
                doc=fake.observe()
                self.assertIn(reason,doc['faults'])
                self.assertTrue(doc['closed'])
                self.assertEqual(fake.calls.count('close'),1)
                self.assertEqual(doc['application_tx_bytes'],0)
                self.assertIsNone(obs.for_panel(model)(fake.time+1))

    def test_wire(self):
        msg=json.loads(SAMPLE)
        self.assertEqual(observation(msg)['wire'],[msg[k] for k in 'bsetrg'])
        for delta in (dict(v=0),dict(v=1400),dict(r=math.pi,g=0),dict(torswitchR=2),
                      dict(b=True),dict(t=float('nan')),dict(g=1e300)):
            with self.assertRaises(RuntimeError):
                PassiveWindow().feed(json.dumps(dict(msg,**delta)).encode()+b'\n',100)

    def test_data_minimization(self):
        sample=PassiveWindow()
        msg=json.loads(SAMPLE)
        del msg['v'],msg['torswitchS']
        sample.feed(b'ignored-private-line\n'+json.dumps(dict(msg,unknown='ignored-field')).encode()+b'\n',10)
        self.assertNotIn('ignored',json.dumps([sample.rows,sample.summary()]))
        self.assertEqual(sample.rows[0]['torque'],[1,None,1,1,1,1])
        self.assertIsNone(sample.rows[0]['volts'])

    def test_control_flow(self):
        f=Fake(SAMPLE[:18],SAMPLE[18:])
        stream=PassiveWindow()
        f.read=stream.reader(f.read,lambda:f.time+1)
        doc=f.observe()
        self.assertEqual(doc['faults'],[])
        self.assertTrue(doc['closed'] and doc['full_window'])
        self.assertEqual(len(stream.rows),1)
        self.assertEqual(f.calls.count("open"),1)
        self.assertEqual(doc['application_tx_bytes'],0)

    def test_no_fill(self):
        for hz in (10,20):
            stream=PassiveWindow(hz)
            ts=5_000_000_000
            stream.feed(SAMPLE,ts)
            view=stream.for_panel(model)
            self.assertIsNone(view(ts-1))
            self.assertIsNone(view(ts+stream.period//2+1))
            self.assertEqual(len(view(ts+1)['skeleton_mm']),8)
            self.assertEqual([r['rx_index'] for r in stream.arrivals([ts-1,ts+1,ts+2])],[None,0,None])
            stream.feed(SAMPLE+SAMPLE,ts+stream.period)
            self.assertIsNone(stream.arrivals([ts+stream.period])[0]['rx_index'])
            self.assertIsNone(view(ts+stream.period))
            with self.assertRaisesRegex(RuntimeError,'CLOCK_ORDER'):
                stream.feed(SAMPLE,ts)

    def test_no_mixed_sources(self):
        a=ImageEvent(0,10,'WIN','REAL_CAMERA')
        b=RobotState(10,'WIN','SYNTHETIC_STATE',(0.,)*6)
        with self.assertRaisesRegex(ValueError,'synthetic and real'):
            synchronize([a],[b],tuple('bsetrg'),50)
        with self.assertRaisesRegex(ValueError,'clock domain'):
            synchronize([a],[RobotState(10,'WSL','REAL_ROBOT_STATE',(0.,)*6)],tuple('bsetrg'),50)

    def test_geometry(self):
        data=(ROOT/'roi.json').read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),ROI_SHA)
        self.assertEqual(read_preview_roi(data),[560,4,1328,1055])
        for xywh in ([640,4,1248,1055],[800,4,1088,1055]):
            item=json.loads(data)
            item['roi'].update(xywh=xywh,cropped_resolution=xywh[2:])
            self.assertEqual(read_preview_roi(json.dumps(item)),xywh)
        for bad in ([560,4,1329,1055],[560,5,1328,1055],[-1,4,1889,1055],[0.0,4,1888,1055]):
            item=json.loads(data)
            item['roi'].update(xywh=bad,cropped_resolution=bad[2:])
            with self.assertRaises(RuntimeError):
                read_preview_roi(json.dumps(item))


if __name__ == '__main__':
    import tempfile
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
    if not result.wasSuccessful():sys.exit(1)
    folder=Path(tempfile.mkdtemp(dir=OUT,prefix='SYNTHETIC_TEST-'))
    points=[]
    stream=PassiveWindow()
    for c in (RAW/'pty-async-10/response.bin').read_bytes().splitlines()[:28]:
        stream.feed(c+b'\n', (stream.last or 10**9) + 100_000_000)
        points.append(stream.for_panel(model)(stream.last+6_000_000))
    (folder/'panel.json').write_text(json.dumps(dict(kind='SYNTHETIC_TEST',points=points)),encoding='utf8')
    (folder/'index.html').write_bytes(render())
    data=dict(kind='SYNTHETIC_TEST',checks=result.testsRun,tests=[synthetic(x) for x in (10,20)])
    (folder/'results.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print(folder,json.dumps(data))
