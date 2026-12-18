"""Stage validated single-camera frames for an independent LeRobot dataset."""
import numpy as np

CAMERA_KEY = 'observation.images.camera'


def dataset_features(width, height, state_names, action_names):
    if min(width,height)<1 or not state_names or not action_names:
        raise ValueError('invalid image or vector schema')
    return {
        CAMERA_KEY: {'dtype':'image','shape':(height,width,3),'names':['height','width','channels']},
        'observation.state': {'dtype':'float32','shape':(len(state_names),),'names':list(state_names)},
        'action': {'dtype':'float32','shape':(len(action_names),),'names':list(action_names)},
    }


def dataset_frame(rgb, state, action, task, *, features, image_ns, state_ns, max_delta_ns):
    if any(type(n) is not int or n<0 for n in (image_ns,state_ns,max_delta_ns)):
        raise ValueError('invalid timestamps')
    if abs(image_ns-state_ns)>max_delta_ns:
        raise ValueError('image/state time delta exceeds pairing limit')
    if rgb.dtype!=np.uint8 or rgb.shape!=tuple(features[CAMERA_KEY]['shape']):
        raise ValueError('expected configured HWC RGB uint8 image')
    if not isinstance(task,str) or not task.strip():
        raise ValueError('task text is required')
    result = {CAMERA_KEY:np.ascontiguousarray(rgb),'task':task}
    for key,value in [('observation.state',state),('action',action)]:
        array = np.asarray(value,dtype=np.float32)
        if array.shape!=tuple(features[key]['shape']) or not np.isfinite(array).all():
            raise ValueError(f'invalid {key} vector')
        result[key] = array
    return result
