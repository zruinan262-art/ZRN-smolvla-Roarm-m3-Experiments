"""001.2 数据协议。只将观测和已记录下发的目标解码为六维物理量，绝不产生发送包。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path

import cv2
import numpy as np

from common import BASE, NAMES, ROI, NS, read, sha
from m3s.camera.roi import load_roi

CONFIG = Path(__file__).with_name("pilot.json")
CFG = read(CONFIG)
# 001／002 已封存的 v1 观测继续绑定原来的像素范围及字节摘要。
# M1-RESUME-001 左扩后启用独立的实时配置，禁止用新框重解释旧样本。
ROI_FILE = BASE.parent / "Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/M3S-SMOL-TRAIN-002.7-M1-RESUME-001/roi-before.json"
STAGES = ["start", "approach", "close", "lift", "carry", "over_basket", "release", "retained", "clear", "end"]
SOURCES = ["windows", "controller", "phone"]
SYN = "SYNTHETIC_TEST"
REAL = "CAPTURE"
TX = "controller_bus_tx_v1"
STREAMS = ["frames", "states", "targets", "intent"]
DTYPE = "S_ABSOLUTE_RAD_OPENING_V1"


class Reject(ValueError):
    """拒收原因以稳定的代码进入隔离索引，便于按原因筛选失败回合。"""


def require(condition, code):
    if not condition:
        raise Reject(code)


def six(a):
    require(isinstance(a, (list, tuple)) and len(a)==6 and
            all(type(v) in (int,float) and math.isfinite(v) for v in a), "NONFINITE_OR_DIMENSION")
    return np.asarray(a, dtype=np.float64)


def physical(raw, domain):
    # 原厂 wire 的 g 随闭合增大。SDK 已经翻转时必须显式声明，禁止重复换算。
    q = six(raw).copy()
    require(domain in ("wire_rad", "sdk_open_rad"), "UNKNOWN_DOMAIN")
    if domain == "wire_rad":
        q[5] = math.pi - q[5]
    return q.astype(np.float32)


def decode_tx(row):
    """调试源为示例固件中实际总线发出的 11…17 号舵机绝对位置计数。
    记录已发送，不保证到位。单位以反馈基准 4096 counts/rev 统一，原始计数始终保留。
    """
    require(row["source"] == TX and row["write_complete"] is True, "ACTION_LABEL_UNAVAILABLE")
    require(row["ids"] == list(range(11,18)), "SERVO_ORDER")
    a = row["sent_counts"]
    require(len(a)==7 and all(type(t) is int and 0 <= t <= 4095 for t in a), "COUNT_RANGE")
    require(row["bounded_counts"] == a and row["bounded_seq"] == row["seq"], "BOUNDED_TX_MISMATCH")
    require(a[1]+a[2] == 4094, "SHOULDER_MISMATCH")
    require(1024 <= a[3] <= 3071 and 700 <= a[6] <= 3396, "POST_LIMIT_RANGE")
    require(row["ack"] in ("UNCONFIRMED", "CONFIRMED") and
            (row["ack"]=="UNCONFIRMED" and row.get("ack_ns") is None and row.get("ack_seq") is None or
             row["ack"]=="CONFIRMED" and row.get("ack_seq")==row["seq"] and
             type(row.get("ack_ns")) is int and row["ack_ns"]>=row["sent_ns"]),
            "ACK_MISMATCH")
    scale = 2*math.pi/4096
    b,s,_,e,w,r,g = a
    wire = [math.pi-b*scale, s*scale-math.pi, e*scale-math.pi/2,
            w*scale-math.pi, math.pi-r*scale, g*scale]
    return physical(wire,"wire_rad")


@lru_cache(maxsize=1)
def verified_roi():
    roi = load_roi(ROI_FILE)
    require(roi is not None and roi.source_size==tuple(CFG["resolution"]) and
            roi.xywh==ROI==tuple(CFG["roi_xywh"]) and CFG["rotate_clockwise_deg"]==0, "ROI_CHANGED")
    return roi


def processor():
    return dict(version=CFG["schema"], profile_sha256=sha(CONFIG), roi_sha256=sha(ROI_FILE),
                xywh=list(verified_roi().xywh), original=[1920,1080], rotate=0, color="RGB",
                transform="JPEG -> RGB -> raw ROI -> aspect-preserving resize -> center zero-pad",
                size=CFG["rgb_size"], order=NAMES, unit="rad", j6="pi-g once on wire", domain=DTYPE)


def rgb(data):
    """单路 V1 仅在真正有图时生成输入。固定纵横比，禁止拿黑图冒充缺失相机。"""
    return _rgb_with_roi(data, verified_roi())


def _rgb_with_roi(data, roi):
    """按调用方已经校验过的版本化 ROI 做同一套缩放与填充。"""
    image = cv2.imdecode(np.frombuffer(data,np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    require(image is not None and image.shape==(1080,1920,3), "BAD_JPEG_OR_SHAPE")
    raw = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    n = CFG["rgb_size"]
    w,h = [round(k*n/max(roi.size)) for k in roi.size]
    crop = roi.apply(raw, (w,h))
    require(4 < float(crop.mean()) < 250 and float(crop.std())>3, "BLACK_OR_BLANK")
    result = np.zeros((n,n,3),np.uint8)
    x,y = (n-w)//2, (n-h)//2
    result[y:y+h,x:x+w] = crop
    return result


@dataclass(frozen=True)
class Clock:
    """同一次现场对时的设备时间及主机前后夹取时间，区间半宽和残差共同界定估计误差。"""
    origin: int
    host: int
    scale: float
    delta_ns: float
    bound_ns: float
    last: int

    @classmethod
    def fit(cls, anchors):
        require(len(anchors)>=3 and all(len(a)==3 and all(type(v) is int and v>=0 for v in a)
                                       for a in anchors), "CLOCK_ANCHORS")
        raw,lo,hi = np.array(anchors,dtype=np.int64).T
        require((np.diff(raw)>0).all() and (lo<=hi).all() and (np.diff(lo)>0).all(), "CLOCK_ORDER")
        x = raw - raw[0]
        y = lo - lo[0] + (hi-lo)/2
        slope,delta = np.polyfit(x,y,1)
        bound = np.max(abs(y-x*slope-delta)+(hi-lo)/2)
        require(abs(slope-1)*1e6<=CFG["max_clock_drift_ppm"], "CLOCK_DRIFT")
        require(bound<=CFG["max_clock_uncertainty_ms"]*1e6, "CLOCK_UNCERTAIN")
        return cls(int(raw[0]),int(lo[0]),float(slope),float(delta),float(bound),int(raw[-1]))

    def map(self, t):
        require(type(t) is int and self.origin<=t<=self.last, "CLOCK_EXTRAPOLATION")
        return self.host+round((t-self.origin)*self.scale+self.delta_ns)

    def summary(self):
        return dict(device_anchor_ns=self.origin, host_anchor_ns=self.host,
                    offset_at_anchor_ns=self.host-self.origin+round(self.delta_ns),
                    slope=self.scale, drift_ppm=(self.scale-1)*1e6, uncertainty_ms=self.bound_ns/1e6)
