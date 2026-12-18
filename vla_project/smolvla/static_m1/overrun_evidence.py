"""RX03-DIAG。仅处理一次已确认的待收队列，未接入本轮实机入口。"""
from windows_rx import Monitor, ALARM, BOOT, SERVO_FAIL
from resume_001.observations import VOLTAGE


class OverrunEvidence:
    """供后续获准的立即返回式接收器使用。无开口、写入、重连或等待代码。

    只在确知读取会立即返回、无待发送数据、单一 CE_OVERRUN 时尝试一次。
    不改变原错误状态。原 RX02 仍会停止并关闭句柄。损坏片段只供故障诊断。
    """
    def __init__(self, status, read_now):
        self.status = status
        self.read_now = read_now
        self.nonblocking_verified = False
        self.record = None

    def queues(self, handle):
        state = self.status(handle)
        n = state["rx_pending"]
        if (self.nonblocking_verified and self.record is None and state["errors"] == 2
                and state["tx_pending"] == 0 and type(n) is int and n > 0):
            limit = min(n, 4096)
            self.record = dict(kind="DAMAGED_FRAGMENT", pending=n, limit=limit, usable=False,
                               training_eligible=False, verified_joint_samples=0)
            try:
                packet = self.read_now(handle, limit)
                if type(packet) is not bytes or len(packet)>limit:
                    raise ValueError("BOUND")
                monitor = Monitor()
                monitor.feed(packet, 0)
                self.record.update(size=len(packet), sha256=monitor.hash.hexdigest(),
                    startup_hint=bool(BOOT.search(packet) or monitor.boot),
                    servo_failure_hint=bool(SERVO_FAIL.search(packet)),
                    voltage_hint=bool(VOLTAGE.search(packet)), alarm_hint=bool(ALARM.search(packet)),
                    marker_codes=[e.get("codes",[]) for e in monitor.events if e.get("codes")],
                    reported_frames=monitor.count["t1051_unverified"])
            except Exception as exc:
                self.record["read_failure"] = type(exc).__name__
        return state
