"""Isolated file/clock tests only. No camera, serial or OS device calls."""
import ast,copy,json,tempfile,unittest,sys
from unittest.mock import patch
import static_read as sr
import assemble as ui
import windows_static as win
import numpy as np
from m3s.camera.fast_track_002.jpeg_transport import publish
from pathlib import Path
def cases(hz):
    period=10**9//hz
    return dict(**win.FLAGS,start_ns=0,end_ns=5000000000,hz=hz,slots=3,
       reads=[[0,0,12_000_000,1797500000012000000,0,True],
              [1,16_000_000,28_000_000,1797500000028000000,0,False],
              [2,period,period+4000,1797500000000000000+period+4000,1,True],
              [3,3*period,3*period+2000,1797500000000000000+3*period+2000,3,True]])
class Offline(unittest.TestCase):
    def test_cadence(self):
        for hz in (10,20):
            self.assertEqual(sr.check_slots(cases(hz),hz),{0,1,3})
    def test_no_copy(self):
        doc=cases(20);doc['reads'][1][-1]=True
        with self.assertRaises(ValueError):sr.check_slots(doc,20)
    def test_non_monotone(self):
        doc=cases(10);doc['reads'][2][2]=0
        with self.assertRaises(ValueError):sr.check_slots(doc,10)
    def test_scope(self):
        for key,value in (("serial_opens",1),("joint_samples",1),("training_eligible",True),("kind","SYNTHETIC_TEST")):
            doc=cases(10);doc[key]=value
            with self.assertRaises(ValueError):sr.guard(doc)
    def test_no_hardware_or_commands(self):
        for name in ("windows_static.py","assemble.py","static_read.py"):
            tree=ast.parse((sr.ROOT/name).read_text())
            for n in ast.walk(tree):
                if isinstance(n,(ast.Import,ast.ImportFrom)):
                    names=[a.name for a in n.names]+[getattr(n,'module','')]
                    self.assertFalse(set(names)&{'serial','roarm_sdk','pyserial','socket','requests','websocket','aiohttp'})
                if isinstance(n,ast.Call):
                    self.assertNotIn(getattr(n.func,'attr',''),('Serial','send_action','move_init','torque_set','drag_teach_start','drag_teach_replay','sendall'))
    def test_slot_readback(self):
        with tempfile.TemporaryDirectory(dir=sr.BASE/'tmp',prefix="SYNTHETIC_TEST-") as tmp:
            base=Path(tmp)
            source=base/'test_only';out=base/'output'
            for hz in (10,20):
                d=cases(hz)
                folder=source/str(hz);folder.mkdir(parents=True)
                sr.save(folder/'reads.json',d)
                for seq,beg,ts,utc,slot,use in d['reads']:
                    if use:
                        data=np.full((1080,1920,3),seq*4,dtype='uint8')
                        publish(folder/f"{slot:04d}.jpgbox",data,stream_id=source.name,sequence=seq,monotonic_ns=ts,
                               wall_ns=utc,sample_sequence=slot,read_start_ns=beg,hz=hz,kind=d['kind'])
                with patch.object(sr,'OUT',out):
                    a,view,index=sr.trial(source,out,hz)
                    self.assertEqual(a['readback'],3)
                    self.assertTrue(2 in a['missed'])
                    self.assertTrue(all(r['action'] is None and r['state'] is None for r in index))
                    self.assertTrue(all(r['angle'] is None and r['sync_ms'] is None for r in view))
                    self.assertEqual(sr.trial(source,out,hz)[0],a)
                    with (out/str(hz)/'frames.mjpg').open('r+b') as f:f.write(b'X')
                    with self.assertRaises(ValueError):sr.trial(source,out,hz)
    def test_directshow_identity(self):
        row=dict(Index=1,Path='usb#vid_05a3&pid_9230&mi_00#test')
        for result in ([],[row,row],[dict(Index=0,Path='usb#vid_05a3&pid_92301')]):
            with patch.object(win,'ps',return_value=result):
                with self.assertRaises(RuntimeError):win.directshow()
        with patch.object(win,'ps',return_value=[row]):self.assertEqual(win.directshow()[0],1)
if __name__=='__main__':unittest.main()
