"""离线执行门控原型。没有网络、ROS 发布或硬件指令入口。"""
import math


class OfflineGuard:
    def __init__(self, timeout, lower, upper, speed_limits):
        vectors = (tuple(lower), tuple(upper), tuple(speed_limits))
        if (not math.isfinite(timeout) or timeout <= 0 or
                any(len(values) != 6 or not all(math.isfinite(v) for v in values) for values in vectors) or
                any(low >= high or speed <= 0 for low, high, speed in zip(*vectors))):
            raise ValueError('invalid offline safety bounds')
        self.timeout = timeout
        self.lower, self.upper, self.speed_limits = vectors
        self.fault = None
        self.last_stamp = None

    def stop(self, reason='OPERATOR_STOP'):
        # 首个故障保留，后续帧和重连不能清除锁存。
        if self.fault is None:
            self.fault = reason
        return self.fault

    def poll(self, now, *, connected):
        if not connected:
            return self.stop('DISCONNECTED')
        if (self.last_stamp is None or not math.isfinite(now) or
                not 0 <= now - self.last_stamp < self.timeout):
            return self.stop('STATE_TIMEOUT')
        return self.fault

    def observe(self, stamp, now, *, connected, alarm=False):
        if self.fault:
            return self.fault
        if not connected:
            return self.stop('DISCONNECTED')
        if alarm:
            return self.stop('DEVICE_ALARM')
        if (not math.isfinite(stamp) or not math.isfinite(now) or
                not 0 <= now - stamp < self.timeout or
                self.last_stamp is not None and
                (stamp <= self.last_stamp or stamp - self.last_stamp >= self.timeout)):
            return self.stop('STATE_TIMESTAMP_INVALID')
        self.last_stamp = stamp
        return None

    def check_segment(self, start, end, duration, now, *, connected, collision_free):
        if self.poll(now, connected=connected):
            return self.fault
        if (len(start) != 6 or len(end) != 6 or
                any(not math.isfinite(v) or not low <= v <= high for pose in (start, end)
                    for v, low, high in zip(pose, self.lower, self.upper))):
            return self.stop('JOINT_LIMIT')
        if (not math.isfinite(duration) or duration <= 0 or
                any(abs(b-a) > limit*duration for a, b, limit in zip(start, end, self.speed_limits))):
            return self.stop('SPEED_LIMIT')
        if collision_free is not True:
            return self.stop('COLLISION_OR_UNCHECKED')
        return None
