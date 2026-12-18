import argparse
import json

import cv2
import numpy as np
import yaml

from calibration import load_calibration, camera_info, rectify


def main(operation):
    parser = argparse.ArgumentParser(description=f'CAM-001 calibration {operation}')
    parser.add_argument('--calibration')
    parser.add_argument('--source')
    parser.add_argument('--evidence')
    parser.add_argument('--resolution',type=int,nargs=2,metavar=('WIDTH','HEIGHT'))
    if operation == 'undistort':
        parser.add_argument('--image',required=True)
        parser.add_argument('--output',required=True)
    args = parser.parse_args()
    try:
        cal = load_calibration(args.calibration,source=args.source,evidence=args.evidence,resolution=args.resolution)
        if operation == 'undistort':
            image = cv2.imread(args.image)
            corrected = rectify(image,cal)
            ok, encoded = cv2.imencode('.png',np.concatenate((image,corrected),axis=1))
            if not ok:
                raise ValueError('could not encode comparison')
            with open(args.output,'xb') as output:
                output.write(encoded.tobytes())
        info = camera_info(cal)
        provenance = dict(source=cal.source,evidence=cal.evidence,input_sha256=cal.sha256)
        if operation == 'convert':
            result = dict(camera_info=info,provenance=provenance)
        elif operation == 'validate':
            result = dict(status='VALID',width=cal.width,height=cal.height,model=cal.model,provenance=provenance)
        else:
            result = dict(status='VALID',camera_info=info,provenance=provenance)
        print(json.dumps(result,indent=2))
        return 0
    except (ValueError,TypeError,KeyError,yaml.YAMLError,OSError,cv2.error) as error:
        print(str(error))
        return 2
