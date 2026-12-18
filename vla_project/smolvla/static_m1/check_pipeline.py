"""Isolated pipeline regression. Uses test frames and a controlled clock. No hardware."""
from pathlib import Path
import json,sys,shutil,tempfile,os,time
import cv2,numpy as np
from unittest.mock import patch
from datetime import datetime,timezone,timedelta
import static_read as a, assemble as ui, windows_static as w
from m3s.camera.fast_track_002 import jpeg_transport
from m3s.camera import camera_config
sys.modules['camera_config']=camera_config
from m3s.camera import capture_core
class Fixture:
    closed=False
    n=0
    ns=0
    epoch=time.time_ns()
    def monotonic_ns(self):return self.ns
    def time_ns(self):return self.epoch+self.ns
    def release(self):self.closed=True
    def set(self,*args):return True
    def isOpened(self):return True
    def getBackendName(self):return "DSHOW"
    def get(self,key):
        return {cv2.CAP_PROP_FRAME_WIDTH:1920,cv2.CAP_PROP_FRAME_HEIGHT:1080,
             cv2.CAP_PROP_FPS:30,cv2.CAP_PROP_FOURCC:cv2.VideoWriter_fourcc(*'MJPG')}[key]
    def read(self):
        self.n+=1
        self.ns+=33_333_333
        b=np.zeros((1080,1920,3),np.uint8)
        cv2.putText(b,'SYNTHETIC_TEST   '+str(self.n),(220,500),cv2.FONT_HERSHEY_SIMPLEX,3,(140,250,210),5)
        return True,b

def run():
    with tempfile.TemporaryDirectory(prefix='SYNTHETIC_TEST-',dir=a.BASE/'tmp') as scratch:
        root=Path(scratch)
        out=root/'report'
        obs=root/'observations'
        out.mkdir()
        (root/"checks").mkdir()
        shutil.copyfile(a.BASE/"checks/circuit.png",root/"checks/circuit.png")
        print("SYNTHETIC_TEST. Offline readback, no devices.",flush=True)
        f=obs/'win-testonly'
        f.mkdir(parents=True)
        proxy=Fixture()
        with patch.dict(sys.modules,{'jpeg_transport':jpeg_transport,'capture_core':capture_core}), \
             patch.object(w,'directshow',return_value=(0,'fixture')),patch.object(cv2,'VideoCapture',return_value=proxy), \
             patch.object(w,'time',proxy),patch.object(capture_core,'time',proxy):
            w.capture(f)
        assert proxy.closed
        w.write(f/'finished.json',dict(**w.FLAGS,errors={},ended_utc=(datetime.now(timezone.utc)+timedelta(seconds=13)).isoformat()))
        with patch.object(a,'OBS',obs),patch.object(a,'OUT',out),patch.object(ui,'OUT',out):
            sample=ui.render(f)
            assert [v['stat']['received'] for v in sample['trials']]==[50,100]
            assert all(v['stat']['paired']==v['stat']['action_count']==0 for v in sample['trials'])
            assert 'win-testonly/20/0099.jpg' in (out/'index.html').read_text()
            assert 'frames' in (out/'index.html').read_text()
            from subprocess import run as command
            testjs="""const {chromium}=require('playwright'),assert=require('node:assert/strict');(async()=>{const b=await chromium.launch({headless:true,ignoreDefaultArgs:['--disable-dev-shm-usage'],args:['--disable-gpu','--disable-background-networking','--no-proxy-server']});try{const p=await b.newPage();let errors=[];p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(6000);await p.goto(process.argv[1],{waitUntil:'domcontentloaded',timeout:15000});for (let index=0;index<2;index++){await p.locator('#rates button').nth(index).click();await p.click('#next');await p.waitForFunction(()=>document.querySelector('#still').naturalWidth==960);assert.match(await p.textContent('#stage'),/采样 2$/);assert.equal(await p.textContent('#axis0 b'),'—');await p.click('#play');await p.waitForFunction(()=>Number(document.querySelector('#seek').value)>=3);await p.click('#play')}assert.deepEqual(errors,[])} finally {await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});"""
            command(['node','-e',testjs,(out/'index.html').as_uri()],check=True,timeout=42)
    print("PASS SYNTHETIC_TEST only. No camera or COM device used.")
if __name__=='__main__':run()
