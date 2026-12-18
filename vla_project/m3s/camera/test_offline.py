"""SYNTHETIC_TEST: no test opens a real camera or a serial device."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

from calibration import CalibrationUnavailable, camera_info, load_calibration, rectify
from camera_config import CameraConfig, load_config
from capture_core import CaptureError, opened_capture, read_frame, timing
from local_frame_transport import publish, receive
from single_camera_interface import CAMERA_KEY, dataset_features, dataset_frame


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.image = np.zeros((48,64,3),np.uint8)
        cls.image[:,:32] = (240,40,0)
        cls.image[:,32:] = (0,40,240)
        cls.video = cls.root/'SYNTHETIC.avi'
        writer = cv2.VideoWriter(str(cls.video),cv2.VideoWriter_fourcc(*'MJPG'),20,(64,48))
        try:
            if not writer.isOpened():
                raise RuntimeError('synthetic video writer unavailable')
            for frame in range(8):
                image = cls.image.copy()
                image[frame,30:34]=(20,200,100)
                writer.write(image)
        finally:
            writer.release()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def cli(self,name,*args, expected=0):
        command = [sys.executable,'-B',str(Path(__file__).with_name(name)),*map(str,args)]
        result = subprocess.run(command,capture_output=True,text=True)
        print(json.dumps(dict(command=command,exit_code=result.returncode,stdout=result.stdout,
                              stderr=result.stderr),ensure_ascii=False))
        self.assertEqual(result.returncode,expected)
        return result.stdout

    def fixture(self, name='cal.json', model='plumb_bob', d=None):
        path = self.root/name
        data = dict(width=64,height=48,distortion_model=model,
                    k=[35,0,32,0,35,24,0,0,1],d=d if d is not None else [-0.18,0.02,0,0],
                    provenance=dict(source='SYNTHETIC_TEST fixture',evidence='SYNTHETIC_TEST'))
        path.write_text(json.dumps(data))
        return path

    def test_01_configuration(self):
        actual = json.loads(self.cli('camera_config.py','--config',Path(__file__).with_name('default_camera.json')))
        self.assertEqual((actual['width'],actual['height'],actual['fps'],actual['pixel_format']),(640,480,20,'MJPG'))
        self.assertEqual(load_config(fps=30).fps,30)
        with self.assertRaises(ValueError):
            CameraConfig(fps=float('nan'))

    def test_02_dimensions_format_rgb(self):
        data=json.loads(self.cli('camera_check.py','--video',self.video,'--rgb'))
        self.assertEqual(data['decoded_shape'],[48,64,3])
        self.assertEqual(data['negotiated']['fourcc'],'MJPG')
        self.assertGreater(data['rgb_sample'][2],220)
        preview=json.loads(self.cli('camera_preview.py','--video',self.video,'--headless','--frames',2))
        self.assertEqual(len(preview['records']),2)

    def test_03_fps_timestamp_and_gap(self):
        for cli in ('camera_fps_test.py','camera_timestamp_check.py','camera_stability_test.py'):
            data=json.loads(self.cli(cli,'--video',self.video,'--frames',8))
            self.assertAlmostEqual(data['source_timeline']['fps'],20)
            self.assertEqual(data['source_timeline']['estimated_missing_frames'],0)
            self.assertEqual(data['arrival']['non_increasing'],0)
        result=timing([{'t':t} for t in (0,50_000_000,150_000_000)],20,'t')
        self.assertEqual(result['estimated_missing_frames'],1)

    def test_04_image_and_recording_outputs(self):
        path=self.root/'capture.png'
        video=self.root/'record.avi'
        log=self.root/'record.json'
        self.cli('camera_capture.py','--video',self.video,'--image',path)
        self.cli('camera_capture.py','--video',self.video,'--record',video,'--frames',5,'--log',log)
        self.assertEqual(cv2.imread(str(path)).shape,(48,64,3))
        self.assertEqual(len(json.loads(log.read_text())['records']),5)
        with opened_capture(CameraConfig(),video) as (handle,_):
            self.assertEqual(int(handle.get(cv2.CAP_PROP_FRAME_COUNT)),5)
        self.assertFalse(handle.isOpened())

    def test_05_transport(self):
        mailbox=self.root/'frame.bin'
        self.cli('local_frame_transport.py','publish',mailbox,'--video',self.video,'--frames',3)
        result=json.loads(self.cli('local_frame_transport.py','receive',mailbox))
        self.assertEqual(result['sequence'],2)
        self.assertEqual(result['shape'],[48,64,3])
        rgb=cv2.cvtColor(self.image,cv2.COLOR_BGR2RGB)
        publish(mailbox,rgb,stream_id='synthetic',sequence=7,monotonic_ns=1,wall_ns=2)
        restored,metadata=receive(mailbox)
        np.testing.assert_array_equal(restored,rgb)
        self.assertEqual(metadata['sequence'],7)
        with mailbox.open('ab') as stream:
            stream.write(b'x')
        with self.assertRaises(ValueError):
            receive(mailbox)

    def test_06_calibration_formats_conversion(self):
        source=self.fixture()
        for name in ('load_camera_calibration.py','validate_camera_calibration.py','calibration_report.py'):
            result=json.loads(self.cli(name,'--calibration',source,'--resolution',64,48))
            self.assertEqual(result['status'],'VALID')
        converted=self.cli('convert_camera_info.py','--calibration',source)
        dest=self.root/'ros-camera-info.yaml'
        dest.write_text(converted)
        cal=load_calibration(dest)
        self.assertEqual(camera_info(cal)['width'],64)
        self.assertEqual(len(camera_info(cal)['p']),12)
        native=self.root/'opencv.yaml'
        native.write_text('%YAML:1.0\n---\nimage_width: 64\nimage_height: 48\n'
                          'distortion_model: plumb_bob\ncamera_matrix: !!opencv-matrix\n'
                          '  rows: 3\n  cols: 3\n  dt: d\n  data: [35,0,32,0,35,24,0,0,1]\n'
                          'distortion_coefficients: [0,0,0,0,0]\n')
        self.assertEqual(load_calibration(native,source='fixture',evidence='SYNTHETIC_TEST').width,64)

    def test_07_reject_missing_and_invalid_calibration(self):
        self.assertIn('CALIBRATION_NOT_AVAILABLE',self.cli('validate_camera_calibration.py',expected=2))
        with self.assertRaises(CalibrationUnavailable):
            load_calibration(self.root/'missing.yaml')
        with self.assertRaises(ValueError):
            load_calibration(self.fixture(),resolution=(128,96))
        for values in ([0,0], [float('nan'),0,0,0]):
            with self.assertRaises(ValueError):
                load_calibration(self.fixture(d=values))

    def test_08_pinhole_and_fisheye_rectification(self):
        path=self.root/'input.png'
        cv2.imwrite(str(path),self.image)
        for model in ('plumb_bob','equidistant'):
            cal=self.fixture(model+'.json',model)
            output=self.root/(model+'.png')
            self.cli('undistort_preview.py','--calibration',cal,'--image',path,'--output',output)
            self.assertEqual(cv2.imread(str(output)).shape,(48,128,3))
            self.assertFalse(np.array_equal(rectify(self.image,load_calibration(cal)),self.image))

    def test_09_single_camera_contract(self):
        features=dataset_features(64,48,['joint'],['joint'])
        frame=dataset_frame(self.image,[0],[0],'synthetic',features=features,image_ns=20,state_ns=21,max_delta_ns=2)
        self.assertEqual(set(frame),{CAMERA_KEY,'observation.state','action','task'})
        self.assertEqual(frame['observation.state'].dtype,np.float32)
        with self.assertRaises(ValueError):
            dataset_frame(self.image,[0],[0],'synthetic',features=features,image_ns=20,state_ns=30,max_delta_ns=2)

    def test_10_read_failure_disconnect_and_release(self):
        class Fake:
            released=False
            def isOpened(self): return True
            def read(self): return False,None
            def release(self): self.released=True
        fake=Fake()
        with self.assertRaises(CaptureError), opened_capture(CameraConfig(),self.video,factory=lambda _:fake) as (handle,_):
            read_frame(handle)
        self.assertTrue(fake.released)
        data=json.loads(self.cli('camera_stability_test.py','--video',self.video,'--frames',9,expected=2))
        self.assertIn('frame read failed',data['error'])
        self.assertEqual(len(data['records']),8)


if __name__ == '__main__':
    unittest.main(verbosity=2,buffer=False)
