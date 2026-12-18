"""Capture profile. Hardware selection is explicit at the command line."""
import argparse
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import math


@dataclass(frozen=True)
class CameraConfig:
    device: int = 0
    width: int = 640
    height: int = 480
    fps: float = 20.0
    pixel_format: str = 'MJPG'
    backend: str = 'auto'

    def __post_init__(self):
        if any(type(v) is not int or v < 0 for v in (self.device,self.width,self.height)):
            raise ValueError('device and dimensions must be nonnegative integers')
        if not self.width or not self.height:
            raise ValueError('dimensions must be positive')
        if type(self.fps) not in (int,float) or not math.isfinite(self.fps) or self.fps <= 0:
            raise ValueError('fps must be finite and positive')
        if self.pixel_format not in ('MJPG','YUV','YUYV','YUY2'):
            raise ValueError('pixel_format must be MJPG, YUV, YUYV or YUY2')
        if self.backend not in ('auto','v4l2','dshow','msmf'):
            raise ValueError('invalid capture backend')


def load_config(path=None, **overrides):
    values = json.loads(Path(path).read_text(encoding='utf-8')) if path else {}
    if not isinstance(values, dict):
        raise ValueError('configuration must be an object')
    values.update({k:v for k,v in overrides.items() if v is not None})
    return CameraConfig(**values)


def config_arguments(parser):
    parser.add_argument('--config')
    parser.add_argument('--device', type=int)
    parser.add_argument('--width', type=int)
    parser.add_argument('--height', type=int)
    parser.add_argument('--fps', type=float)
    parser.add_argument('--pixel-format')
    parser.add_argument('--backend')


def config_from_args(args):
    return load_config(args.config, **{key:getattr(args,key) for key in asdict(CameraConfig())})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    config_arguments(parser)
    print(json.dumps(asdict(config_from_args(parser.parse_args())), indent=2))
