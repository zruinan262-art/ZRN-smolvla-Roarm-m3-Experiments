"""M1-RX02，仅 Windows 的已核对 COM4。主机只有读取权限，不重置线路、不清空串口队列。"""
import ctypes as c
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SITE = Path(r"F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\static\rx-20261217T130639Z")
ID = "M3S-SMOL-TRAIN-002.7-M1-RX02"
PRIOR = Path(r"F:\VLA_Resources\RoArm-M3-S\Offline\M3S-USB-001\05-acceptance.json")
PRIOR_SHA = "aa15ebe578f38364649246e01f0976aa98fb7ffa90d90b949be4ea8abf8481f7"
DURATION = 10
DWORD, WORD, BYTE, PTR = c.c_uint32, c.c_uint16, c.c_uint8, c.c_void_p
GENERIC_READ = 0x80000000
INVALID = PTR(-1).value
GET_LINES, GET_STATS, BAUD_ONLY = 0x1B0078, 0x1B008C, 0x1B0004
STATS = ("rx", "tx", "frame", "overrun", "overflow", "parity")


class DCB(c.Structure):
    # Win32 DCB 的位字段共占一个 DWORD。仅解码，不重写控制线配置。
    _fields_ = [("length", DWORD), ("baud", DWORD), ("flags", DWORD),
                ("reserved", WORD), ("xon_lim", WORD), ("xoff_lim", WORD),
                ("bits", BYTE), ("parity", BYTE), ("stop", BYTE),
                ("chars", BYTE * 5), ("reserved1", WORD)]

    def view(self):
        return dict(baud=self.baud, bits=self.bits, parity=self.parity, stop_code=self.stop,
                    dtr_mode=(self.flags >> 4) & 3, rts_mode=(self.flags >> 12) & 3,
                    flags=self.flags, software_flow=bool(self.flags & 0x300),
                    cts_dsr_flow=bool(self.flags & 0x0C))


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def store(path, doc):
    temp = path.with_suffix(".partial")
    with temp.open("x", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, allow_nan=False)
    temp.rename(path)


def target(rows, expected, mapping, live, port, audit):
    # 安装时的 Silabser 数字后缀不作为身份。实时设备实例、端口名和两个映射必须相符。
    relevant = [r for r in rows if re.search(r"\(COM4\)", r.get("Name") or "", re.I)
                or (r.get("PNPDeviceID") or "").upper() == expected]
    row = relevant[0] if len(relevant) == 1 else {}
    def safe_name(name):
        return name if re.fullmatch(r"\\Device\\[a-zA-Z0-9_-]{1,45}", name, re.I) else "OTHER"
    checks = dict(unique=len(relevant) == 1,
                  cp210x=expected.startswith("USB\\VID_10C4&PID_EA60\\"),
                  instance=(row.get("PNPDeviceID") or "").upper() == expected,
                  label=bool(re.search(r"\(COM4\)", row.get("Name") or "", re.I)),
                  healthy=row.get("Status") == "OK" and row.get("ConfigManagerErrorCode") == 0,
                  service=(row.get("Service") or "").lower() == "silabser",
                  device_port=port.upper() == "COM4",
                  registry=len(live) == 1 and bool(re.fullmatch(r"\\Device\\Silabser[0-9]+", live[0], re.I)),
                  dos_link=len(live) == 1 and mapping.lower() == live[0].lower())
    audit.update(checks=checks, count=len(relevant), pnp_error=row.get("ConfigManagerErrorCode"),
                 dos=safe_name(mapping), registry=[safe_name(n) for n in live],
                 installed_name=mapping.lower() == r"\device\silabser0")
    require(all(checks.values()), "MISMATCH_" + "_".join(k for k,v in checks.items() if not v))
    return dict(utc=utc(), com="COM4", instance_match=True, vid_pid="10C4:EA60",
                driver="silabser", mapping=mapping, status="OK", pnp_error=0, audit=audit)


class Win:
    """只使用同步读取。状态查询来自驱动，不能代替示波器对 EN、DTR、RTS 的观测。"""
    def __init__(self):
        require(c.sizeof(DCB) == 28 and DCB.bits.offset == 18, "ABI")
        k = c.WinDLL("kernel32", use_last_error=True)

        def entry(name, result, *args):
            fn = getattr(k, name)
            fn.restype, fn.argtypes = result, args
            return fn

        self.create = entry("CreateFileW", PTR, c.c_wchar_p, DWORD, DWORD, PTR, DWORD, DWORD, PTR)
        self.query = entry("QueryDosDeviceW", DWORD, c.c_wchar_p, c.c_wchar_p, DWORD)
        self.get = entry("GetCommState", c.c_int, PTR, PTR)
        self.status = entry("ClearCommError", c.c_int, PTR, PTR, PTR)
        self.timeouts = entry("SetCommTimeouts", c.c_int, PTR, PTR)
        self.io = entry("DeviceIoControl", c.c_int, PTR, DWORD, PTR, DWORD, PTR, DWORD, PTR, PTR)
        self.receive = entry("ReadFile", c.c_int, PTR, PTR, DWORD, PTR, PTR)
        self.release = entry("CloseHandle", c.c_int, PTR)
        self.buf = c.create_string_buffer(4096)

    @staticmethod
    def check(result):
        if not result:
            raise c.WinError(c.get_last_error())

    def inventory(self):
        import winreg
        self.audit = dict(utc=utc())
        raw = PRIOR.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == PRIOR_SHA, "BASELINE_CHANGED")
        expected = json.loads(raw.decode("utf-8-sig"))["InstanceId"].upper()
        ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        cmd = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$rows=@(Get-CimInstance -ClassName Win32_PnPEntity -Filter "PNPClass='Ports' OR DeviceID LIKE '%VID_10C4%'" |
    Where-Object {$_.Present -and ($_.Name -match '\(COM4\)' -or $_.PNPDeviceID -match 'VID_10C4&PID_EA60')} |
    Select-Object PNPDeviceID,Name,Service,Status,ConfigManagerErrorCode)
ConvertTo-Json -InputObject $rows -Compress
"""
        r = subprocess.run([str(ps), "-NoProfile", "-NonInteractive", "-Command", cmd],
                           capture_output=True, timeout=24)
        require(r.returncode == 0, "PNP_QUERY_FAILED")
        location = "SYSTEM\\CurrentControlSet\\Enum\\" + expected + "\\Device Parameters"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, location, 0, winreg.KEY_READ) as key:
            port = winreg.QueryValueEx(key, "PortName")[0]
        live = []
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM", 0, winreg.KEY_READ) as key:
            for i in range(winreg.QueryInfoKey(key)[1]):
                name, value, _ = winreg.EnumValue(key, i)
                if value.upper() == "COM4":
                    live.append(name)
        buf = c.create_unicode_buffer(1024)
        self.check(self.query("COM4", buf, len(buf)))
        return target(json.loads(r.stdout.decode("utf-8-sig")), expected, buf.value, live, port, self.audit)

    def open_rx(self):
        # 只读、独占、OPEN_EXISTING。失败直接退出，没有第二种打开方式。
        h = self.create(r"\\.\COM4", GENERIC_READ, 0, None, 3, 0, None)
        self.check(h != INVALID and h is not None)
        return h

    def state(self, h):
        d = DCB(length=c.sizeof(DCB))
        self.check(self.get(h, c.byref(d)))
        return d.view()

    def configure(self, h, d):
        # 仅在必要时配置 USB 串口波特率，不用 SetCommState 改写 DTR/RTS。
        if d["baud"] != 115200:
            value, done = DWORD(115200), DWORD()
            self.check(self.io(h, BAUD_ONLY, c.byref(value), 4, None, 0, c.byref(done), None))
        # MAXDWORD + 0 + 0 立即返回缓冲内已有数据，整个窗口有时限。
        self.check(self.timeouts(h, (DWORD * 5)(0xFFFFFFFF, 0, 0, 0, 0)))

    def query_driver(self, h, op):
        require(op in (GET_LINES, GET_STATS), "INVALID_QUERY")
        out = (DWORD * (1 if op == GET_LINES else 6))()
        done = DWORD()
        ok = self.io(h, op, None, 0, out, c.sizeof(out), c.byref(done), None)
        if not ok:
            code = c.get_last_error()
            if code not in (1, 5, 22, 50, 87, 120):
                raise c.WinError(code)
            return dict(available=False, winerror=code)
        if done.value != c.sizeof(out):
            return dict(available=False, size=done.value)
        if op == GET_LINES:
            return dict(available=True, mask=out[0], dtr=bool(out[0] & 1), rts=bool(out[0] & 2))
        return dict(available=True, **dict(zip(STATS, out)))

    def queues(self, h):
        # 读取并确认驱动错误标志，不清理接收数据。
        flags, stat = DWORD(), (DWORD * 3)()
        self.check(self.status(h, c.byref(flags), stat))
        return dict(errors=flags.value, rx_pending=stat[1], tx_pending=stat[2])

    def read(self, h):
        done = DWORD()
        self.check(self.receive(h, self.buf, len(self.buf), c.byref(done), None))
        return self.buf.raw[:done.value]

    def close(self, h):
        self.check(self.release(h))


# 仅落盘白名单内的启动信息和计数。未知串口行可能包含 SSID、密码等私人内容。
BOOT = re.compile(rb"(?i)(?:rst:\s*0x[0-9a-f]+|boot:\s*0x[0-9a-f]+|ESP-ROM:|ets\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d|waiting for download|SPI_FAST_FLASH_BOOT|DOWNLOAD_BOOT|brownout detector|Guru Meditation|Rebooting\.\.\.|load:0x[0-9a-f]+,len:|entry 0x[0-9a-f]+)")
STARTUP = (b"Initialize LittleFS", b"Initialize the pins used for 12V", b"Power up the servos",
           b"ServoCtrl init", b"Bus servos status check", b"All bus servos status checked",
           b"Init failed, skip moveInit", b"Moving BASE_JOINT", b"Reset joint torque",
           b"WiFi init.", b"http & web init.", b"ESP-NOW init.", b"RoArm-M3 started",
           b"Application initialization settings")
SERVO_FAIL = re.compile(rb"Servo ID:\s*(\d{1,3})\s+status:\s*failed\.", re.I)
ALARM = re.compile(rb"(?i)overcurrent|temperature is too high|unlock the torque|moving \w+ to (?:initPos|middle)|mechanical blockage")
CODES = re.compile(rb"(?i)(rst|boot):\s*(0x[0-9a-f]{1,8})(?:\s*\(([A-Z0-9_]{1,48})\))?")
ERROR_BITS = {1: "RXOVER", 2: "OVERRUN", 4: "PARITY", 8: "FRAME", 16: "BREAK"}


class Monitor:
    byte_limit=256000
    def __init__(self):
        self.pending = b""
        self.hash = hashlib.sha256()
        self.events = []
        self.count = Counter()
        self.servos = Counter()
        self.blocks = []
        self.stop = None
        self.boot = False
        self.last_servo = set()

    def feed(self, data, ms):
        self.hash.update(data)
        self.count["bytes"] += len(data)
        self.blocks.append([ms, len(data)])
        combined = self.pending + data
        # 扫描跨块的 ROM 复位头，即使固件未换行也立即报告。
        rom = BOOT.search(combined)
        app = next((m for m in STARTUP if m in combined), None)
        if rom or app:
            self.boot = True
            self.stop = "BOOT_SIGNATURE"
            self.events.append(dict(ms=ms, mark=rom[0].decode("ascii") if rom else app.decode("ascii"),
                                    codes=[m[0].decode("ascii") for m in CODES.finditer(combined)][:6]))
        if ALARM.search(combined):
            self.stop = "ALARM"
            self.events.append(dict(ms=ms, mark="ALARM"))
        parts = combined.split(b"\n")
        self.pending = parts.pop()
        for line in parts:
            line = line.rstrip(b"\r")
            self.count["lines"] += 1
            try:
                line.decode("utf8")
            except UnicodeError:
                self.count["invalid_utf8_lines"] += 1
            self.count["unexpected_control_bytes"] += sum(x < 32 and x != 9 for x in line)
            for m in SERVO_FAIL.finditer(line):
                sid = m[1].decode("ascii")
                self.servos[sid] += 1
                if sid not in self.last_servo:
                    self.events.append(dict(ms=ms, mark="SERVO_FEEDBACK_FAILED", servo=sid))
                    self.last_servo.add(sid)
            if line.lstrip().startswith(b"{"):
                try:
                    msg = json.loads(line)
                    if isinstance(msg, dict) and msg.get("T") == 1051:
                        self.count["t1051_unverified"] += 1
                except (ValueError, RecursionError):
                    self.count["malformed_json"] += 1
        if len(self.pending) > 8192 or self.count["bytes"] > self.byte_limit:
            self.stop = "UNEXPECTED_STREAM"

    def summary(self):
        times = [row[0] for row in self.blocks]
        gaps = [round(b-a, 3) for a, b in zip(times, times[1:])]
        return dict(n_bytes=self.count["bytes"], n_lines=self.count["lines"], tail=len(self.pending),
                    sha256=self.hash.hexdigest(), counts=dict(self.count), servo_fail=dict(self.servos),
                    first_ms=times[0] if times else None, last_ms=times[-1] if times else None,
                    longest_interblock_ms=max(gaps, default=None), read_ms_bytes=self.blocks,
                    markers=self.events, boot_signature=self.boot,
                    reset_cause="UNDETERMINED", physical_pin_levels=None, hardware_loss=None)


def check_state(d, lines):
    require(d["bits"] == 8 and d["parity"] == d["stop_code"] == 0
            and d["flags"] & 1 and not (d["flags"] & 0x0C4E)
            and not d["software_flow"], "FORMAT_OR_FLOW_UNSAFE")
    require(d["dtr_mode"] == d["rts_mode"] and d["dtr_mode"] in (0, 1),
            "CONTROL_MODES_UNSAFE")
    if lines["available"]:
        require(lines["dtr"] == lines["rts"], "ASYMMETRIC_LINES")


def sample(api, h, doc, tag, ms):
    d = api.state(h)
    lines = api.query_driver(h, GET_LINES)
    obs = dict(t=tag, ms=ms(), dcb=d, lines=lines)
    doc["port_states"].append(obs)
    check_state(d, lines)
    return d, lines


def queues(api, h, doc, ms):
    status = api.queues(h)
    flags = status["errors"]
    if flags or status["tx_pending"]:
        doc["serial_alerts"].append(dict(ms=ms(), **status,
                  decoded=[name for bit, name in ERROR_BITS.items() if flags & bit]))
        raise RuntimeError("COM_ERROR_OR_TX_PENDING")
    return status


def problem(exc):
    if isinstance(exc, KeyboardInterrupt):
        return "USER_STOP"
    if isinstance(exc, RuntimeError):
        return str(exc)[:64]
    return type(exc).__name__ + "_" + str(getattr(exc, "winerror", None))


def listen(api, step, now=time.monotonic_ns, pause=time.sleep):
    """一次有限观察。异常和中断都关闭已打开的唯一句柄。没有任何循环重连路径。"""
    doc = dict(id=ID, step=step, utc=utc(), access="GENERIC_READ", application_tx_bytes=0,
               action_adapter="LOCKED", training_eligible=False, robot_hz=None, target_hz=10,
               before_open_rx=None, after_close_rx=None, opened=False, closed=False,
               port_states=[], serial_alerts=[], driver_stats=[], faults=[], full_window=False)
    stream = Monitor()
    h = None
    t0 = now()

    def ms():
        return round((now() - t0) / 1e6, 3)

    try:
        doc["before"] = api.inventory()
        doc["requested_utc"] = utc()
        t0 = now()
        h = api.open_rx()
        doc.update(opened=True, open_ms=ms(), opened_utc=utc())
        initial, start_lines = sample(api, h, doc, "open", ms)
        doc["queue_at_open"] = queues(api, h, doc, ms)
        doc["driver_stats"].append(api.query_driver(h, GET_STATS))
        doc["baud_config_needed"] = initial["baud"] != 115200
        api.configure(h, initial)
        active, lines = sample(api, h, doc, "receive", ms)
        require(active == dict(initial, baud=115200) and lines == start_lines, "CONFIG_MISMATCH")
        doc["receive_start_ms"] = ms()
        deadline = now() + DURATION * 10**9
        next_check = now()
        while now() < deadline:
            queues(api, h, doc, ms)
            chunk = api.read(h)
            if chunk:
                stream.feed(chunk, ms())
                require(not stream.stop, stream.stop)
            if now() >= next_check:
                if lines["available"]:
                    observed = api.query_driver(h, GET_LINES)
                    doc["line_polls"] = doc.get("line_polls", 0) + 1
                    if observed != lines:
                        doc["changed_lines"] = dict(ms=ms(), lines=observed)
                        raise RuntimeError("LINES_CHANGED")
                next_check = now() + 100_000_000
            if not chunk:
                pause(0.005)
        doc["receive_end_ms"] = ms()
        doc["queue_at_end"] = queues(api, h, doc, ms)
        last = sample(api, h, doc, "before_close", ms)
        require(last == (active, lines), "STATE_CHANGED")
        doc["driver_stats"].append(api.query_driver(h, GET_STATS))
        a, b = doc["driver_stats"]
        if a["available"] and b["available"]:
            delta = {k: b[k] - a[k] for k in STATS}
            doc["driver_delta"] = delta
            require(delta["rx"] >= 0 and all(delta[k] == 0 for k in STATS[1:]), "COUNTER_ALERT")
        doc["full_window"] = True
    except (Exception, KeyboardInterrupt) as exc:
        doc["faults"].append(problem(exc))
        if "before" not in doc:
            doc["identity_failure"] = getattr(api, "audit", None)
    finally:
        if h is not None:
            doc["close_start_ms"] = ms()
            try:
                api.close(h)
                doc.update(closed=True, closed_ms=ms(), closed_utc=utc())
            except (Exception, KeyboardInterrupt) as exc:
                doc["faults"].append("CLOSE_" + problem(exc))
    doc["rx"] = stream.summary()
    if doc["opened"]:
        try:
            doc["after"] = api.inventory()
        except (Exception, KeyboardInterrupt) as exc:
            doc["faults"].append("POST_" + problem(exc))
            doc["post_identity_failure"] = getattr(api, "audit", None)
    if any(stream.count[k] for k in ("invalid_utf8_lines", "unexpected_control_bytes", "malformed_json")):
        doc["faults"].append("SUSPECT_DATA")
    doc["finished_utc"] = utc()
    return doc


def may_repeat(doc):
    return (doc["step"] == 1 and doc["opened"] and doc["closed"] and doc["full_window"]
            and not doc["faults"] and not doc["rx"]["boot_signature"] and "after" in doc)


def display(doc):
    rx = doc["rx"]
    print(f"第 {doc['step']} 次    打开 {doc['opened']}    关闭 {doc['closed']}    收到 {rx['n_bytes']} B    应用发送 0 B")
    if doc["faults"]:
        print("已停止", doc["faults"])
    elif not rx["n_bytes"]:
        print("静默。无法判断是否复位或验证有效数据传输。")
    else:
        print("本窗口未见启动标记。舵机反馈失败计数", rx["servo_fail"])
    print("保持动力隔离和支撑。")


def main():
    require(os.name == "nt" and BASE == SITE and len(sys.argv) == 1 and sys.stdin.isatty(),
            "WINDOWS_CONSOLE_ONLY")
    field = json.loads((BASE / "checks/onsite.json").read_text(encoding="utf8"))
    cfg = json.loads((BASE / "windows/phase1.json").read_text(encoding="utf8"))
    require(field["id"] == "M3S-SMOL-TRAIN-002.7-M1-RX01" and field["main_power_switch"] == "OFF"
            and field["servo_power_isolated"] is True and field["arm_reliably_supported"] is True
            and field["usb_type_c"] == "CONNECTED" and field["scope"] == "COM4_PASSIVE_RX_ONLY"
            and cfg["target_hz"] == 10 and cfg["hardware_next_phase"] is False
            and cfg["action_adapter"] == "LOCKED", "SCOPE")
    folder = BASE / "observations"
    require(not (folder / "started.json").exists(), "SESSION_ALREADY_USED")
    api = Win()
    print("M1-RX02  COM4  115200  只收不发  主电源 OFF  动力隔离  可靠支撑")
    print("远离运动范围。打开串口可能触发 ESP32 复位。异常按 Ctrl+C 结束。")
    print("输入 1 核对设备并观察 10 秒，其他键退出。")
    if input("Start [1] > ").strip() != "1":
        return
    store(folder / "started.json", dict(id=ID, utc=utc(), source_sha256=hashlib.sha256(
        Path(__file__).read_bytes()).hexdigest(), local_start=True))
    first = listen(api, 1)
    store(folder / "open.json", first)
    display(first)
    result = "STOPPED" if first["faults"] else "CLOSED_ONCE"
    if may_repeat(first):
        print("首次句柄已关闭。请观察设备是否重启、异响或出现其他异常。")
        print("若有异常请直接回车结束，不要重连。")
        print("仅现场无异常且仍断电有支撑时，输入 2 做一次 10 秒重连观察。")
        if input("Reopen [2] > ").strip() == "2":
            second = listen(api, 2)
            store(folder / "reopen.json", second)
            display(second)
            result = "STOPPED" if second["faults"] else "CLOSED_TWICE"
    store(folder / "finished.json", dict(id=ID, utc=utc(), status=result, next_phase=False))
    print("本次结束。请勿上电，无需再次运行。")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as exc:
        print("已停止，请保持断电。", problem(exc))
        sys.exit(1)
