"""RX03 只对应 2026-12-17 本次授权。复用 RX02 的独占只读句柄及异常关闭逻辑。"""
import hashlib
import json
import math
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import windows_rx as rx
from resume_001.observations import PassiveWindow, VOLTAGE

ID = "M3S-SMOL-TRAIN-002.7-M1-RX03"
SITE = Path(r"F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\static\rx-20261217T142042Z")
LIVE = SITE.parent / "resume-20261217T134916Z/preview-dk_gi_n0/current.json"
OBS = SITE / "observations"
CHECK = SITE / "checks"
SOURCES = ("rx03_once.py", "windows_rx.py", "resume_001/observations.py", "phase1.json")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def preview():
    # 只读现有相机心跳，不占用视频设备。串口与相机分进程，不能拿心跳做同步样本。
    d = load(LIVE)
    return {k: d[k] for k in ("pid", "utc", "stage", "read_seq", "display_acks",
                               "displayed_source_seq", "roi", "encode_error", "saved")}


class Once:
    """只能委托指定的读操作。锁在请求句柄之前落盘，即使错误或进程退出也不复用。"""
    def __init__(self, device, folder, real=False):
        self.device, self.folder, self.real = device, folder, real
        self.attempts = self.closes = self.calls = 0
        self.data = PassiveWindow(10)
        self.receipts = []
        self.alerts = []
        self.reported = []
        self.eligible = False
        self.state = device.state
        self.configure = device.configure
        self.query_driver = device.query_driver

    def inventory(self):
        try:
            row = self.device.inventory()
        finally:
            self.audit = getattr(self.device, "audit", None)
        if not self.attempts:
            rx.require(row["com"] == "COM4" and row["vid_pid"] == "10C4:EA60"
                       and row["status"] == "OK" and row["instance_match"]
                       and len(row["audit"]["checks"]) == 9 and all(row["audit"]["checks"].values()),
                       "DEVICE_ID")
            if self.real:
                cam = preview()
                age = (datetime.now(timezone.utc)-datetime.fromisoformat(cam["utc"])).total_seconds()
                rx.require(cam["stage"] == "PREVIEW" and cam["roi"] == [560,4,1328,1055]
                           and -1 <= age <= 8 and not cam["encode_error"], "PREVIEW_INACTIVE")
                rx.store(self.folder / "preflight.json", dict(port=row, preview=cam, utc=rx.utc()))
            self.eligible = True
        return row

    def open_rx(self):
        rx.require(self.eligible and not self.attempts, "ONE_OPEN_ONLY")
        self.eligible = False
        # 不管 CreateFileW 成功与否，不能再尝试。独立排他标志也跨进程生效。
        with (self.folder / "attempt.json").open("x", encoding="utf8") as f:
            json.dump(dict(id=ID, utc=rx.utc(), port="COM4", access="GENERIC_READ",
                           exclusive=True, allowed_attempts=1, tx_allowed=False), f)
            f.flush()
            os.fsync(f.fileno())
        self.attempts += 1
        return self.device.open_rx()

    def read(self, h):
        raw = self.device.read(h)
        at = time.monotonic_ns()
        self.calls += 1
        if raw:
            # 先提取必要字段，未知文本只保留长度和摘要，避免记录 Wi-Fi 等配置。
            text = self.data.pending + raw
            # 即使六轴校验拒收，也可查验原始数字。未知键、字符串、异常值均不写入。
            for line in text.split(b"\n")[:-1]:
                if not line.lstrip().startswith(b"{"):
                    continue
                try:
                    msg = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if isinstance(msg,dict) and msg.get("T") == 1051:
                    keys = ("T", *"bsetrgxyzv", "tit", *("t"+k for k in "BSETRG"),
                            *("torswitch"+k for k in "BSETRG"))
                    fields = {k:msg[k] for k in keys if type(msg.get(k)) in (int,float)
                              and -1e9 < msg[k] < 1e9 and math.isfinite(msg[k])}
                    self.reported.append(dict(rx_ns=at, fields=fields, verified=False))
            flags = []
            for name, regex in (("VOLTAGE", VOLTAGE), ("SERVO", rx.SERVO_FAIL),
                                ("ALARM", rx.ALARM), ("BOOT", rx.BOOT)):
                if regex.search(text):
                    flags.append(name)
            if flags:
                self.alerts.append(dict(rx_ns=at, flags=flags))
            self.receipts.append([at, len(raw)])
            try:
                self.data.feed(raw, at)
            except RuntimeError:
                # 让 RX02 先把当前块记入自身的启动/告警日志，随后在下一次读之前立即停止。
                if self.data.reason is None:
                    raise
        return raw

    def queues(self, h):
        rx.require(not self.data.reason, self.data.reason)
        return self.device.queues(h)

    def close(self, h):
        self.device.close(h)
        self.closes += 1
        if self.real:
            print("COM4 CLOSED", rx.utc(), "reads", self.calls, flush=True)


def observe(dev, folder, *, real=False, **clock):
    wrapped = Once(dev, folder, real)
    d = rx.listen(wrapped, 1, **clock)
    d["receiver_id"], d["id"] = d["id"], ID
    d.update(open_attempts=wrapped.attempts, successful_closes=wrapped.closes,
             reads=wrapped.calls, block_times_ns=wrapped.receipts, alerts=wrapped.alerts,
             feedback=wrapped.data.summary(), rows=wrapped.data.rows,
             reported_t1051=wrapped.reported, arm_commands=0,
             reset_observed=None, physical_power_measured=False, paired_samples=0,
             next_phase=False, reconnect_allowed=False)
    if wrapped.data.reason and wrapped.data.reason not in d["faults"]:
        d["faults"].append(wrapped.data.reason)
    if d["rx"]["sha256"] != wrapped.data.monitor.hash.hexdigest():
        d["faults"].append("RX_DIGEST")
    return d


def main():
    rx.require(os.name == "nt" and sys.flags.isolated and sys.dont_write_bytecode
               and len(sys.argv) == 1 and SITE.drive == "F:" and rx.DURATION == 10, "SCOPE")
    auth = load(CHECK / "onsite.json")
    cfg = load(HERE / "phase1.json")
    sources = {name: sha(HERE/name) for name in SOURCES}
    rx.require(auth["id"] == ID and auth["files"] == sources and auth["confirmed_by_user"]
               and auth["main_power_switch"] == "OFF" and auth["servo_power_isolated"]
               and auth["arm_reliably_supported"] and auth["usb_type_c"] == "CONNECTED"
               and auth["scope"] == "COM4_PASSIVE_RX_ONLY" and auth["open_limit"] == 1
               and auth["duration_s"] == 10 and auth["tx_limit"] == 0 and not auth["reconnect"]
               and cfg["action_adapter"] == "LOCKED" and not cfg["training_eligible"]
               and not cfg["hardware_next_phase"] and shutil.disk_usage(SITE).free > 2**31, "AUTH")
    # 目录只允许创建一次。不开启 RX02 的交互式重连入口，不启动相机或其他服务。
    OBS.mkdir(exist_ok=False)
    rx.store(OBS/"started.json", dict(id=ID, utc=rx.utc(), files=sources,
                                     onsite_sha256=sha(CHECK/"onsite.json"), preview=preview()))
    print("RX03 COM4 identity check, one passive attempt only", flush=True)
    d = observe(rx.Win(), OBS, real=True)
    rx.store(OBS/"open.json", d)
    status = "CLOSED_ONCE" if d["full_window"] and d["closed"] and not d["faults"] else "STOPPED"
    rx.store(OBS/"finished.json", dict(id=ID, utc=rx.utc(), status=status, next_phase=False,
                                      open_sha256=sha(OBS/"open.json"), preview=preview()))
    rx.display(d)
    return 0 if status == "CLOSED_ONCE" else 2


if __name__ == "__main__":
    sys.exit(main())
