"""Read calibrated optics with provenance and exact resolution checks."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import re

import cv2
import numpy as np
import yaml


class CalibrationUnavailable(ValueError):
    pass


class CalibrationLoader(yaml.SafeLoader):
    pass


CalibrationLoader.add_constructor('tag:yaml.org,2002:opencv-matrix',
                                  lambda loader,node: loader.construct_mapping(node,deep=True))


@dataclass(frozen=True)
class Calibration:
    width: int
    height: int
    model: str
    k: np.ndarray
    d: np.ndarray
    r: np.ndarray
    p: np.ndarray | None
    source: str
    evidence: str
    sha256: str


def array(raw, shape=None):
    if isinstance(raw,dict):
        dims = (raw['rows'],raw['cols'])
        if any(type(value) is not int or value<=0 for value in dims):
            raise ValueError('invalid matrix dimensions')
        result = array(raw['data'],dims)
    else:
        result = np.asarray(raw)
        if result.dtype.kind not in 'iuf':
            raise ValueError('matrix values must be numeric')
        result = result.astype(np.float64)
    if shape is not None:
        result = result.reshape(shape)
    if not np.isfinite(result).all():
        raise ValueError('non-finite matrix value')
    return result


def load_calibration(path, *, source=None, evidence=None, resolution=None):
    if path is None or not Path(path).is_file():
        raise CalibrationUnavailable('CALIBRATION_NOT_AVAILABLE')
    raw = Path(path).read_bytes()
    text = re.sub(r'^%YAML:1\.0\s*','',raw.decode('utf-8-sig'))
    data = yaml.load(text,Loader=CalibrationLoader)
    if not isinstance(data,dict):
        raise ValueError('calibration must be a mapping')
    provenance = data.get('provenance',{})
    if not isinstance(provenance,dict):
        raise ValueError('provenance must be a mapping')
    source = source or provenance.get('source')
    evidence = evidence or provenance.get('evidence')
    accepted = ('FACTORY_UNIT_CALIBRATION','FACTORY_MODEL_REFERENCE','THIRD_PARTY_REFERENCE',
                'SYNTHETIC_ESTIMATE','SYNTHETIC_TEST','USER_CALIBRATION')
    if not isinstance(source,str) or not source.strip() or evidence not in accepted:
        raise ValueError('explicit source and evidence classification required')
    if 'camera_info' in data:
        data = data['camera_info']
        if not isinstance(data,dict):
            raise ValueError('camera_info must be a mapping')
    width = data.get('image_width',data.get('width'))
    height = data.get('image_height',data.get('height'))
    if any(type(value) is not int or value<=0 for value in (width,height)):
        raise ValueError('positive calibration image_width and image_height required')
    if resolution is not None and (width,height) != tuple(resolution):
        raise ValueError('calibration resolution does not match image')
    if any(data.get(key,0) not in (0,1) for key in ('binning_x','binning_y')):
        raise ValueError('binned CameraInfo requires an explicitly transformed calibration')
    roi = data.get('roi') or {}
    if not isinstance(roi,dict) or any(roi.get(key,0) for key in ('x_offset','y_offset','width','height')):
        raise ValueError('cropped CameraInfo requires explicit calibration for the crop')
    model = data.get('distortion_model',data.get('model'))
    model = {'pinhole':'plumb_bob','fisheye':'equidistant'}.get(model,model)
    choices = {'plumb_bob':(4,5),'rational_polynomial':(8,12,14),'equidistant':(4,)}
    if model not in choices:
        raise ValueError('explicit supported distortion model required')
    k = array(data.get('camera_matrix',data.get('k',data.get('K'))),(3,3))
    d = array(data.get('distortion_coefficients',data.get('d',data.get('D')))).reshape(-1)
    if len(d) not in choices[model]:
        raise ValueError('distortion coefficient count incompatible with model')
    if not np.allclose(k[2],[0,0,1]) or k[0,0]<=0 or k[1,1]<=0 or not np.isclose(k[1,0],0):
        raise ValueError('invalid intrinsics')
    r_raw = data.get('rectification_matrix',data.get('r',data.get('R')))
    p_raw = data.get('projection_matrix',data.get('p',data.get('P')))
    r = np.eye(3) if r_raw is None else array(r_raw,(3,3))
    p = None if p_raw is None else array(p_raw,(3,4))
    if not np.allclose(r.T@r,np.eye(3),atol=1e-5) or not np.isclose(np.linalg.det(r),1):
        raise ValueError('rectification must be a rotation')
    if p is not None and (p[0,0]<=0 or p[1,1]<=0 or not np.allclose(p[2,:3],[0,0,1])):
        raise ValueError('invalid projection matrix')
    return Calibration(width,height,model,k,d,r,p,source,evidence,hashlib.sha256(raw).hexdigest())


def camera_info(cal):
    if cal.p is None and not np.allclose(cal.r,np.eye(3)):
        raise ValueError('rectified projection required for nonidentity rotation')
    projection = cal.p if cal.p is not None else np.column_stack((cal.k,np.zeros(3)))
    return dict(width=cal.width,height=cal.height,distortion_model=cal.model,
                k=cal.k.ravel().tolist(),d=cal.d.tolist(),r=cal.r.ravel().tolist(),
                p=projection.ravel().tolist(),binning_x=0,binning_y=0,
                roi=dict(x_offset=0,y_offset=0,width=0,height=0,do_rectify=False))


def rectify(frame, cal):
    size = (cal.width,cal.height)
    if frame is None or frame.shape[:2] != size[::-1]:
        raise ValueError('calibration resolution does not match image')
    projection = np.array(camera_info(cal)['p']).reshape(3,4)[:,:3]
    create_maps = cv2.fisheye.initUndistortRectifyMap if cal.model=='equidistant' else cv2.initUndistortRectifyMap
    maps = create_maps(cal.k,cal.d,cal.r,projection,size,cv2.CV_32FC1)
    return cv2.remap(frame,*maps,interpolation=cv2.INTER_LINEAR)
