"""M3S-PHONE-001 只测本地采集逻辑，设备不参与，不把合成时间当实机时间。"""
from pathlib import Path
import json
import tempfile
import unittest
from .phone_demo import Recorder, LIMIT_NS
from .phone_timeline import merge,anchor_states

STA='192.168.1.88'
ROOT=Path('/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.0afvnkbj')


def feedback():
    state=json.loads((ROOT/'observation.json').read_text())['wire_state']
    return dict(T=-15,**dict(zip(('b','s','e','t','r','g'),state['positions_rad'])),
                **dict(zip('xyz',state['xyz_mm'])),tit=state['tilt_rad'],
                Stalltor=False,Stalltep=False,Stallvol=0)


class Sink:
    def __init__(self):
        self.stdin=self
        self.ids=[]
    def write(self,data):
        self.ids.append(data)


class TestRecord(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.r=Recorder(self.folder,True,1)
        self.r.worker_ready=True
        self.sink=Sink()
        self.jpeg=(ROOT/'raw.jpg').read_bytes()
        self.meta=json.loads((ROOT/'observation.json').read_text())['camera']
        self.stamp=99_000_000_000
        self.ready=json.dumps(dict(T=50,sta=' IP:'+STA,ssid='ignore_me'))

    def tearDown(self):
        if not self.r.video.closed:
            self.r.finish('TEST')

    def image(self, delta):
        self.r.push_frame(self.jpeg,self.meta,self.stamp+delta,self.stamp+delta,
                          self.r.vision.analyze(self.jpeg))

    def test_receive(self):
        self.r.receive(self.ready,STA,self.stamp,self.stamp)
        self.r.receive(json.dumps(feedback()),STA,self.stamp,self.stamp)
        self.image(20_000_000)
        self.r.submit(self.sink)
        self.r.submit(self.sink)
        self.r.receive(json.dumps(dict(T=400,fake='ignore_me')),STA,self.stamp+1,self.stamp+1)
        out=self.r.finish('TEST')
        self.assertEqual(self.sink.ids,[b'000001\n'])
        self.assertEqual(out['matched_states'],1)
        doc=json.loads((self.folder/'000001/observation.json').read_text())
        self.assertEqual(doc['host_read_delta_ns'],20_000_000)
        self.assertEqual(doc['action_adapter'],'LOCKED')
        for f in self.folder.rglob('*.json*'):
            self.assertNotIn('ignore_me',f.read_text())

    def test_alarm(self):
        self.r.receive(self.ready,STA,self.stamp,self.stamp)
        with self.assertRaises(RuntimeError):
            self.r.receive(json.dumps(dict(feedback(),Stalltep=True)),STA,self.stamp,self.stamp)
        self.image(1)
        self.assertIsNone(self.r.candidate())

    def test_unmatched(self):
        self.r.receive(json.dumps(feedback()),STA,self.stamp,self.stamp)
        self.image(LIMIT_NS+1)
        self.assertIsNone(self.r.candidate())
        self.r.receive(self.ready,STA,self.stamp,self.stamp)
        self.assertIsNone(self.r.candidate())
        self.assertEqual(self.r.finish('TEST')['matched_states'],0)

    def test_mismatch_and_invalid(self):
        with self.assertRaises(RuntimeError):
            self.r.receive(self.ready,'192.168.1.87',self.stamp,self.stamp)
        with self.assertRaises(ValueError):
            self.r.receive(json.dumps(dict(feedback(),g=None)),STA,self.stamp,self.stamp)
        self.assertFalse(self.r.verified_sta)

    def test_timeline(self):
        log=dict(schema='M3S-PHONE-001/v1',page='/',start_ms=10,end_ms=1800,events=[
            dict(ms=50,what='down',code='B L'),dict(ms=54,what='request',code='T123'),
            dict(ms=1700,what='up',code='B L')])
        f=[dict(camera=dict(sample_sequence=22,wall_ns=55_000_000),host_rx_ns=1010)]
        s=[dict(host_wall_ns=80_000_000,received_monotonic_ns=999)]
        matches=merge(log,f,s,5)
        self.assertEqual(matches['events'][0]['frame_delta_ms'],0)
        self.assertEqual(matches['events'][1]['state_delta_ms'],-4)
        self.assertIsNone(matches['events'][2]['state_rx_ns'])
        self.assertIsNone(matches['events'][2]['sample_sequence'])
        log['events'][0]['code']='arbitrary form text'
        with self.assertRaises(ValueError):
            merge(log,f,s,0)

    def test_clock_reversal_and_hole(self):
        f=[dict(camera=dict(sample_sequence=i,wall_ns=t),host_rx_ns=t+10)
           for i,t in enumerate([100_000_000,1_100_000_000])]
        s=[dict(host_wall_ns=10-i,received_monotonic_ns=t)
           for i,t in enumerate([100_000_000,500_000_000,1_100_000_000])]
        self.assertEqual([r['sample_sequence'] for r in anchor_states(f,s)],[0,1])

    def test_repeated_and_cancelled_presses(self):
        def e(t,k,i):
            return dict(ms=t,what=k,press=i,code='T123' if k=='request' else 'B L')
        phone=dict(schema='M3S-PHONE-001/v1',page='/',start_ms=0,end_ms=2200,
                   events=[e(0,'down',1),e(1,'request',None),e(50,'request',None),e(95,'up',1),
                           e(180,'down',2),e(680,'up',2),e(720,'down',3),e(1330,'up',3),
                           e(1350,'down',4),e(1390,'cancel',4),e(1400,'down',5)])
        result=merge(phone,[],[],0)['touches']
        self.assertEqual(result['by_button']['B L'],dict(total=3,short=2,long=1))
        self.assertEqual(result['excluded_event_indexes'],[8,9,10])


class TestRecorderEnd(unittest.IsolatedAsyncioTestCase):
    async def test_capture_term_saves_evidence(self):
        """用本地临时文件和模拟信号回调中止采集。不开相机、网络或模型。"""
        import asyncio
        import signal
        from types import SimpleNamespace
        from unittest.mock import patch
        from . import phone_demo as demo
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            mailbox=base/'dummy'
            mailbox.write_bytes(b'offline')
            loop=asyncio.get_running_loop()
            def install(number, callback):
                self.assertEqual(number,signal.SIGTERM)
                loop.call_soon(callback)
            # 让空文件只走等待分支，直至模拟的 SIGTERM 回调被处理。
            meta={'stream_id':'fixture','sample_sequence':1,'wall_ns':demo.time.time_ns()}
            with (patch.object(demo,'OUT',base),
                  patch.object(demo,'current_camera',return_value=(mailbox,'fixture')),
                  patch.object(demo,'read_packet',return_value=(b'',meta)),
                  patch.object(signal,'getsignal',return_value=signal.SIG_DFL),
                  patch.object(loop,'add_signal_handler',side_effect=install),
                  patch.object(loop,'remove_signal_handler') as removed,
                  patch.object(demo,'observe_arm') as arm,
                  patch('builtins.print')):
                result=await demo.observe(SimpleNamespace(seconds=2,budget=0,observe_sta=None))
                arm.assert_not_called()
                removed.assert_called_once_with(signal.SIGTERM)
            summary=json.loads(next(base.glob('camera-check-*/summary.json')).read_text())
            self.assertEqual(result,2)
            self.assertEqual(summary['reason'],'INTERRUPTED_SIGTERM')
            self.assertEqual(summary['actuator_commands'],0)
            self.assertTrue(next(base.glob('camera-check-*/matches.json')).is_file())
