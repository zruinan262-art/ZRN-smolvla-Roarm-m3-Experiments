"""M1-B。只消费接收端送来的字节和时间戳。不创建串口、线程、网络或控制报文。

复用 RX02 启动与警报检测。所有时间均由读取方提供，不能拿 UI 的刷新时刻代替。
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from windows_rx import Monitor, require

FIELDS = 'bsetrg'
VOLTAGE = re.compile(rb'(?i)low operating voltage|input voltage is too high')
NS = 1_000_000_000


def number(value):
    return type(value) in (int,float) and math.isfinite(value)


def unique(items):
    row = dict(items)
    require(len(items)==len(row), 'DUPLICATE_JSON_KEY')
    return row


def parse(line, ns):
    """保留线上弧度与 SDK 开度。可选字段缺失一律给出未知，不写入任意串口文本。"""
    d = json.loads(line.decode('utf8'), object_pairs_hook=unique)
    if not isinstance(d,dict) or type(d.get('T')) is not int or d['T'] != 1051:
        return None
    require(all(number(d.get(k)) for k in (*FIELDS,'x','y','z','tit')), 'MALFORMED_T1051')
    wire = [d[k] for k in FIELDS]
    require(all(abs(v)<=2*math.pi for v in wire) and all(abs(d[k])<=5000 for k in 'xyz'), 'UNSUPPORTED_DOMAIN')
    require(not (abs(wire[4]-math.pi)<.00001 and abs(wire[5])<.00001), 'HISTORICAL_J5_J6_SIGNATURE')
    v = d.get('v')
    if v is not None:
        require(number(v) and 0<=v<=10000, 'MALFORMED_VOLTAGE')
    torque = [d.get('torswitch'+k.upper()) for k in FIELDS]
    require(all(k is None or type(k) is int and k in (0,1) for k in torque), 'MALFORMED_TORQUE')
    return dict(wire_rad=wire, q=[*wire[:5], math.pi-wire[5]], xyz_mm=[d[k] for k in 'xyz'],
                tilt=d['tit'], rx_ns=ns, volts=None if v is None else v/100, torque=torque,
                axis_ok=None, axis_ns=None, axis_seq=None, temperature=None, current=None,
                fresh=None, action=None, training_eligible=False)


class PassiveWindow:
    """10/20 Hz 为考核窗口，绝不向板卡设置频率。每一个字节块只打一次接收时间戳。"""
    def __init__(self, hz=10):
        require(type(hz) is int and hz in (10,20), 'RATE')
        self.period = NS//hz
        self.hz = hz
        self.monitor = Monitor()
        self.rows = []
        self.rejected = Counter()
        self.reason = None
        self.first = self.last = None
        self.pending = b''

    def feed(self, block, rx_ns):
        require(self.reason is None, 'STOPPED')
        require(type(rx_ns) is int and rx_ns>0 and (self.last is None or self.last<=rx_ns), 'CLOCK_ORDER')
        require(type(block) is bytes and 0<len(block)<=4096, 'BLOCK')
        if self.first is None:
            self.first = rx_ns
        self.last = rx_ns
        self.monitor.feed(block, (rx_ns-self.first)/1e6)
        all_bytes = self.pending+block
        if self.monitor.stop:
            self.reason = self.monitor.stop
        elif self.monitor.servos:
            self.reason = 'SERVO_COMM_FAILURE'
        elif VOLTAGE.search(all_bytes):
            self.reason = 'VOLTAGE_ALARM'
        elif self.monitor.count['unexpected_control_bytes'] or self.monitor.count['invalid_utf8_lines']:
            self.reason = 'LINE_ENCODING'
        if self.reason:
            self.pending = b''
            raise RuntimeError(self.reason)
        *lines, self.pending = all_bytes.split(b'\n')
        if len(self.pending)>2048 or any(len(s)>2048 for s in lines):
            self.reason = 'LINE_TOO_LONG'
            raise RuntimeError(self.reason)
        for line in lines:
            if not line.lstrip().startswith(b'{'):
                continue
            try:
                row = parse(line, rx_ns)
            except (ValueError, RecursionError, OverflowError, RuntimeError) as e:
                self.reason = str(e) if isinstance(e,RuntimeError) else 'MALFORMED_JSON'
                raise RuntimeError(self.reason) from None
            if row is None:
                self.rejected['OTHER_JSON'] += 1
                continue
            row['rx_index'] = len(self.rows)
            row['coalesced'] = bool(self.rows and self.rows[-1]['rx_ns']==rx_ns)
            if row['coalesced']:
                self.rows[-1]['coalesced'] = True
            self.rows.append(row)
            # 仅沿用 0.84 样例的告警边界作异常提示，不能反向据此宣告供电安全。
            if row['volts'] is not None and not (6 < row['volts'] < 12.90):
                self.reason = 'CHECK_SUPPLY'
                raise RuntimeError(self.reason)

    def summary(self):
        delta = [b['rx_ns']-a['rx_ns'] for a,b in zip(self.rows,self.rows[1:])]
        return dict(target_hz=self.hz, messages=len(self.rows), rx_hz=None if not sum(delta) else
                    NS*len(delta)/sum(delta), coalesced=sum(r['coalesced'] for r in self.rows),
                    tail_bytes=len(self.pending), reason=self.reason, rejected=dict(self.rejected),
                    per_axis_hz=None, hardware_loss=None, fresh_verified=0, paired_verified=0,
                    actual_sync_ms=None, training_eligible=False, action_targets=0,
                    application_tx_bytes=0, action_adapter='LOCKED')

    def arrivals(self, frames):
        """同一 Windows 单调时钟下单向查找各图像之前的最近完整包。仅为收包诊断。

        不用未来状态、不重复配对，不将相机读回等同曝光或将串口收齐等同逐轴采样。
        """
        require(not self.reason, 'REJECTED_STREAM')
        period = self.period
        out, used, i, prev = [], -1, -1, -1
        for t in frames:
            require(type(t) is int and prev<t, 'CAMERA_ORDER')
            prev = t
            while i+1 < len(self.rows) and self.rows[i+1]['rx_ns']<=t:
                i += 1
            matched, gap = None, None
            if i>used and not self.rows[i]['coalesced'] and 0<=t-self.rows[i]['rx_ns']<=period//2:
                matched, used = i, i
                gap = (t-self.rows[i]['rx_ns'])/1e6
            out.append(dict(camera_ns=t, rx_index=matched, arrival_ms=gap, sync_ms=None,
                            verified=False, action=None))
        return out

    def reader(self, source, now):
        """为 RX02.read 添加回调。由上游负责句柄，接收失败直接抛出以执行原有 finally。"""
        def receive(handle):
            data = source(handle)
            ns = now()
            if data:
                self.feed(data, ns)
            return data
        return receive

    def for_panel(self, model):
        """预览只用图像时刻之前且未过期的报文。缺包、故障和粘连时间戳均清空数值。"""
        def snapshot(image_ns):
            if self.reason or not self.rows:
                return None
            r = self.rows[-1]
            age = image_ns-r['rx_ns']
            if r['coalesced'] or not 0<=age<=self.period//2:
                return None
            return panel_row(r, model, self.summary()['rx_hz'], age/1e6)
        return snapshot


def panel_row(row, model, rate, gap):
    """用既有 URDF 正向运动学提供 GUI 坐标。板端末端位置与模型位置分别保留。"""
    mats = model.fk(row['q'])
    pts = [(mats[k][:3,3]*1000).round(4).tolist() for k in (*model.NODES,'hand_tcp')]
    return dict(row, skeleton_mm=pts, rx_hz=rate, arrival_ms=gap)
