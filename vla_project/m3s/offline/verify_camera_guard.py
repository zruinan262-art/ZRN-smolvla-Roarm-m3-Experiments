from pathlib import Path
import json,sys,tempfile,subprocess
import cv2
import numpy as np
import fit
from target import OBJECT
from verify_preparation import fixture
from camera_geometry import CameraGeometry, CALIBRATIONS
from extrinsics import BoardPose, detect_board
from roi import load_roi
from guard import OfflineGuard

root=Path('/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.7/1080p')
root.mkdir(parents=True, exist_ok=True)
run=Path(tempfile.mkdtemp(prefix='synthetic-offline.',dir=root))
print(run,flush=True)
size=(1920,1080)
assert not CameraGeometry(CALIBRATIONS,resolution=size).models
fixture(run/'fixture',size)
script=Path(fit.__file__)
subprocess.run([sys.executable,'-B',str(script),str(run/'fixture'),str(run/'results'),
                       '--synthetic','--size','1920x1080'],check=True)
models=CameraGeometry(run/'results',resolution=size,evidence='SYNTHETIC_TEST')
assert len(models.models)==2 and not CameraGeometry(run/'results',resolution=size).models
roi=load_roi('/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/roi.json')
assert roi.source_size==size
raw=None
for path in (run/'fixture'/'validation').glob('*.png'):
    image=cv2.imread(str(path))
    try:
        detected=detect_board(roi.apply(image),size,roi)
        baseline=detect_board(image,size)
    except ValueError:
        continue
    if np.mean(np.linalg.norm(detected-baseline[::-1],axis=1)) < np.mean(np.linalg.norm(detected-baseline,axis=1)):
        detected=detected[::-1]
    raw=image
    break
assert raw is not None
delta=np.max(np.linalg.norm(detected-baseline,axis=1))
assert delta<.5
mask=np.arange(len(OBJECT))%2==0
lens_out={}
for mode in models.models:
    pose=BoardPose(models,mode,detected[mask],OBJECT[mask,:2])
    lens_out[mode]=pose.validate(detected[~mask],OBJECT[~mask,:2])
    assert max(x['rms_mm'] for x in lens_out[mode].values()) < .5
assert models.image(raw,'fisheye').shape==raw.shape

def guard():
    g=OfflineGuard(.2,[-1]*6,[1]*6,[.2]*6)
    assert g.observe(1.,1.05,connected=True) is None
    return g
def segment(g,end=(.01,)*6,now=1.1,connected=True,collision=True):
    return g.check_segment((0,)*6,end,.1,now,connected=connected,collision_free=collision)
assert segment(guard()) is None
faults = [
    (segment(guard(),end=(2,)*6),'JOINT_LIMIT'),
    (segment(guard(),end=(.05,)*6),'SPEED_LIMIT'),
    (segment(guard(),connected=False),'DISCONNECTED'),
    (segment(guard(),now=1.3),'STATE_TIMEOUT'),
    (segment(guard(),collision=None),'COLLISION_OR_UNCHECKED'),
    (guard().observe(1.0,1.1,connected=True),'STATE_TIMESTAMP_INVALID'),
    (guard().observe(1.1,1.11,connected=True,alarm=True),'DEVICE_ALARM')]
for actual,expected in faults: assert actual==expected,(actual,expected)
g=guard()
g.stop()
assert g.observe(1.1,1.12,connected=True)=='OPERATOR_STOP'
assert segment(g)=='OPERATOR_STOP'
report=dict(roi=roi.descriptor(),max_roi_corner_delta_px=float(delta),pose_holdout=lens_out,
            rejected_720p_on_1080p=True,rejected_synthetic_in_real_loader=True,
            expected_faults=[expected for _,expected in faults]+['OPERATOR_STOP_LATCHED'])
(run/'verification.json').write_text(json.dumps(report,indent=2))
print('OFFLINE_VERIFIED',run,flush=True)
