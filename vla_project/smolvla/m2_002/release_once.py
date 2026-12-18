"""M2-004 单次现场卸力。独立于记录器，禁止重发、重连和恢复。"""
import ctypes as c
import hashlib
import math,time,secrets,threading
from record_m2 import MS,e,require
from setup_mvp import port,joint,CHECK
from reader import StreamTrial
import station_m2 as station

# RoArm-M3_module.h:42–59,123–148。按原始六轴反馈而非夹爪开度比较。
STEP=math.tau/4096
TARGET=(STEP,-math.pi/2-STEP,math.pi-STEP,-STEP,STEP,math.pi-STEP)
OFF=b'{"T":210,"cmd":0}\n'

SESSION_ID="M2-004-UI-002"
# 录像给出的回折约 4.4 秒。延迟只安排一次回读，不能证明动作结束。
READBACK_MS=6000
REFERENCE=e.BASE/"runs"/"M2-004"
def reference():
    raw=(REFERENCE/"raw.bin").read_bytes()
    require(hashlib.sha256(raw).hexdigest()=="62c4f3a9f33b45c2fde08c82e3a96732fe0d43b23d5707c4aad75c9f400b22da","起点原始反馈不匹配")
    require(e.sha(REFERENCE/"session.json")=="7b54c8ad749e3b922a4a2e7aac7fc3fc2ca03593a737321bb2f91b173e8d44ce","上次预检记录不匹配")
    old=e.read(REFERENCE/"session.json")
    require(old["closed"] and old["release_written"] is False and "attempt_ns" not in old and
            old["requests"][0]["valid"] and old["torque_commands"]==0,"上次状态不确定")
    row=joint.status_line(raw,old["requests"][0]["rx_ns"])
    joint.safety(row,None)
    return row

def difference(row,expected):
    return [abs(a-b) for a,b in zip(row["wire_rad"],expected)]

def position(row,initial):
    joint.safety(row,None)
    if max(difference(row,TARGET))<=STEP*1.0001:return "折叠"
    # 展开起点沿用已归档静态观测的一致性检查。不可把任意拖动姿态当成起点。
    try:joint.safety(row,initial)
    except RuntimeError as exc:
        if str(exc)!="STATIC_CHANGE":raise
        raise RuntimeError("起始姿态偏离已记录的展开参考，已拦截") from None
    return "展开"

def review(row):
    delta=" / ".join(f"{math.degrees(b-a):+.1f}°" for a,b in zip(row["wire_rad"],TARGET))
    return angles(row)+" · 扭矩 1 / 1 / 1 / 1 / 1 / 1 · 预计各轴变化 "+delta

def angles(row):
    return "J1–J6 线值 "+" / ".join(f"{math.degrees(x):.2f}°" for x in row["wire_rad"])+f' · {row["volts"]:.2f} V'

# m3_web_page.h:1123 cmdInit。禁止替换成包含肩部校准的 T100。
INIT=b'{"T":102,"base":0,"shoulder":0,"elbow":1.5707965,"wrist":0,"roll":0,"hand":3.1415926,"spd":0,"acc":10}\n'

class LocalPort(port.Host):
    attempted=False
    def release_once(self,h):
        require(type(self.trial) is Release,"WRONG_ACTION")
        self._write_once(h,OFF)

    def init_once(self,h):
        require(type(self.trial) is Init,"WRONG_ACTION")
        self._write_once(h,INIT)

    def _write_once(self,h,wire):
        t=self.trial
        require(h is not None and h==self._handle and not self.attempted and self._calls==2,"ONCE")
        require(t.kind==e.REAL and t.approved and t.outstanding is None and t.committed,"NO_APPROVAL")
        p=self.reader
        p.check()
        require(p.paused.is_set() and p.pause.is_set(),"READER_ACTIVE")
        q=p.check_queue("before_release")
        require(not q["rx_pending"] and not q["tx_pending"] and p.inbox.empty(),"BUS_NOT_QUIET")
        require(self.state(h)==t.receipt["dcb"] and self.query_driver(h,e.rx.GET_LINES)==t.receipt["lines"],"LINES_CHANGED")
        t.guard()
        require(t.position(t.observed[-1],t.initial)==t.pose,"START_CHANGED")
        require(0<=t.now()-t.observed[-1]["rx_ns"]<150*MS and t.now()<t.expires,"STALE")
        n=e.rx.DWORD()
        buf=c.create_string_buffer(wire)
        self.attempted=True
        t.receipt["attempt_ns"]=t.now()
        self.check(self._send(h,buf,len(wire),c.byref(n),None))
        require(n.value==len(wire),"SHORT_WRITE")

class Release(StreamTrial):
    session_id=SESSION_ID
    code="T210"
    target=TARGET
    written="release_written"
    position=staticmethod(position)
    review=staticmethod(review)
    def reference(self):return reference()
    def send(self,d,h):
        d.release_once(h)
        self.receipt.update(release_written=True,torque_commands=1)
        self.note("已写入一次 T210，固件可能正在折叠。远离运动范围，等待读回")

    def verify(self):
        if max(difference(self.after,TARGET))>80*STEP:return "回读偏离归档折叠终点，停止操作"

    def __init__(self,dev,kind,path,check,confirm,note):
        super().__init__(dev,kind,e.Stamp(),time.sleep,check,lambda:None)
        self.path,self.confirm,self.note=path,confirm,note
        self.after=None
        self.result=""
        self.approved=self.committed=False
        self.receipt.update(id=self.session_id,kind=kind,firmware_target_rad=self.target,training_eligible=False)
        self.receipt[self.written]=False
        self.started=False

    def read_after(self,h):
        # 一次回读，不能把全零反馈解释成承托安全或七个舵机全部健康。
        p=self.device.reader
        p.hold()
        r=self.outstanding=dict(index=2,tx_bytes=None,tx_ns=self.now())
        self.receipt["post"]=r
        try:
            r["tx_bytes"]=self.device.send105(h)
            require(r["tx_bytes"]==len(joint.WIRE),"SHORT_WRITE")
        finally:p.release()
        data=b""
        while True:
            block,ns=self.poll(h)
            require(ns-r["tx_ns"]<=joint.TIMEOUT_NS,"POST_TIMEOUT")
            data+=block
            require(len(data)<=2048,"LONG_LINE")
            if b"\n" not in data:
                time.sleep(.001)
                continue
            line,_,tail=data.partition(b"\n")
            if line.rstrip(b"\r")==joint.WIRE[:-1] and not r.get("echo"):
                r["echo"]=True
                data=tail
                continue
            require(not tail,"MULTIPLE_RESPONSES")
            row=joint.status_line(line,ns)
            r.update(rx_ns=ns,decoded=row)
            self.outstanding=None
            require(7<=row["volts"]<=12.6,"VOLTAGE_RANGE")
            return row

    def run_once(self):
        require(not self.started,"ONCE")
        self.started=True
        d=self.device
        log=self.receipt
        h=None
        problem=None
        try:
            self.initial=self.reference()
            self.note("正在核对 COM4、驱动和设备实例")
            info=log["before"]=d.inventory()
            require(info["com"]=="COM4" and info["instance_match"] and info["vid_pid"]=="10C4:EA60" and info["status"]=="OK","IDENTITY")
            self.guard()
            log["attempts"]=1
            h=d.open_fixed()
            log.update(opened=True,open_ns=self.now())
            fmt=log["dcb"]=d.state(h)
            lines=log["lines"]=d.query_driver(h,e.rx.GET_LINES)
            e.rx.check_state(fmt,lines)
            require(fmt["baud"]==115200 and fmt["flags"]==1 and lines["available"] and lines["mask"]==0,"SERIAL_MODE")
            log["initial"]=d.query_driver(h,e.rx.GET_STATS)
            d.configure_io(h)
            require(d.state(h)==fmt and d.query_driver(h,e.rx.GET_LINES)==lines,"DCB_CHANGED")
            self.armed=True
            self.note("已连接，检查启动告警及六轴状态")
            self.quiet_until(h,self.now()+joint.QUIET_NS)
            self.event("RX06")
            self.exchange(h,None,self.now())
            first=self.observed[0]
            self.pose=log["start_pose"]=self.position(first,self.initial)
            self.quiet_until(h,self.now()+200*MS)
            require(self.confirm(first),"未确认或已取消")
            self.approved=True
            self.expires=self.now()+1000*MS
            self.guard()
            log["rx06_pass"]=True
            self.event("RX07+08")
            d.reader.hold()
            self.exchange(h,0,self.now())
            require(len(self.observed)==2,"NO_FRESH_STATE")
            require(self.position(self.observed[1],self.initial)==self.pose,"起始姿态发生变化")
            require(max(abs(a-b) for a,b in zip(first["wire_rad"],self.observed[1]["wire_rad"]))<STEP*1.0001,"关节发生变化")
            e.put(self.path/"intent.json",dict(id=log["id"],kind=self.kind,utc=e.rx.utc(),pre=self.observed,review=self.review(first)))
            p=d.reader
            p.hold()
            try:
                self.guard()
                self.committed=True
                self.send(d,h)
            finally:p.release()
            self.quiet_until(h,self.now()+READBACK_MS*MS)
            self.after=self.read_after(h)
            problem=self.verify()
            self.quiet_until(h,self.now()+100*MS)
        except Exception as exc:problem=e.rx.problem(exc)
        finally:
            self.armed=False
            if h is not None:
                try:
                    d.close(h)
                    log.update(closed=True,closes=1)
                except Exception:problem="关闭 COM4 未确认"
            reader=getattr(d,"reader",None)
            problem=problem or getattr(reader,"fault",None)
            prefix=self.code+" 已写入一次" if log[self.written] else ("写入结果未知，禁止重试" if "attempt_ns" in log else "未发送 "+self.code)
            parts=[prefix]
            if problem:parts.append(problem)
            elif self.code=="Web INIT T102":parts.append("回读接近归位目标 · "+angles(self.after))
            if self.after is not None:
                flags=self.after["torque"]
                parts.append("J1–J6 扭矩回报 "+" / ".join(map(str,flags)))
                if self.code=="T210":parts.append("仍有扭矩开启" if any(flags) else "全零也可能包含舵机读失败，请现场核对")
            elif self.committed:parts.append("扭矩未知，禁止重试")
            elif self.observed:parts.append(angles(self.observed[0]))
            self.result=" · ".join(parts)
            log.update(reason=problem,result=self.result,driver=d.diagnostics)
            e.put(self.path/"session.json",log)
            e.create(self.path/"raw.bin",bytes(reader.raw if reader else self.raw))

class Init(Release):
    session_id="M2-005-INIT-001"
    code="Web INIT T102"
    written="init_written"
    target=(0,0,1.5707965,0,0,3.1415926)

    def reference(self):
        raw=(e.BASE/"runs"/SESSION_ID/"raw.bin").read_bytes()
        require(hashlib.sha256(raw).hexdigest()=="5c3689843eaf4b05f15ff6e452b6c19d2871effdbcf39ad8d5b1f3af47a54373","折叠参考不匹配")
        return joint.status_line(raw.splitlines()[-1],1)

    def validate_state(self,row):
        self.position(row,self.initial)

    def position(self,row,initial):
        joint.validate_domain(row)
        require(row["torque"] in ([0]*6,[1]*6),"六轴扭矩不一致")
        require(max(difference(row,initial["wire_rad"]))<=4*STEP,"偏离已记录折叠起点，禁止归位")
        return "折叠，扭矩回报 "+str(row["torque"][0])

    def review(self,row):
        delta=" / ".join(f"{math.degrees(b-a):+.1f}°" for a,b in zip(row["wire_rad"],self.target))
        return angles(row)+" · "+self.pose+" · 目标变化 "+delta+" · 可能立即运动或留下待执行目标，未回到目标时禁止恢复扭矩"

    def send(self,d,h):
        d.init_once(h)
        self.receipt.update(init_written=True,motion_commands=1)
        self.note("已发送一次 Web INIT，远离整臂和夹爪，等待读回")

    def verify(self):
        joint.validate_domain(self.after)
        if max(difference(self.after,self.target))>20*STEP:return "未确认归位，禁止重试或恢复扭矩"
        if self.after["torque"]!=[1]*6:return "扭矩状态未确认，禁止重试或恢复扭矩"

class Onsite:
    """同一前台标签、一次性挑战、短时有效。只持有本机固定命令，拒绝自定义报文。"""
    def __init__(self,rec,root,action=Release):
        self.action=action
        self.rec=rec
        self.path=root/(rec.session_id+"-OFF" if getattr(rec,"continuous",False) else action.session_id)
        self.owner=self.nonce=None
        self.active=self.used=self.cancelled=self.accepted=False
        self.text="已使用，禁止自动重连" if self.path.exists() else ""
        self.until=self.last=0
        self.trial=None

    def available(self):
        return self.rec.phase=="ready" or (self.action is Init and self.rec.phase=="saved"
                and self.rec.trial is not None and self.rec.trial.receipt.get("closed") is True)

    def snapshot(self,owner,visible):
        with self.rec.lock:
            mine=self.active and owner==self.owner
            if mine and visible:self.last=time.monotonic()
            if mine and not visible and not self.accepted:
                self.cancelled=True
                self.nonce=None
            return dict(available=self.available(),active=self.active,used=self.used or self.path.exists(),text=self.text,
                        nonce=self.nonce if mine and visible else None,mine=mine,remaining=max(0,math.ceil(self.until-time.monotonic())))

    def guard(self):
        require(not self.cancelled,"已取消")
        require(time.monotonic()-self.last<1.6 and time.monotonic()-self.rec.visible<1.6,"页面或相机失联")

    def note(self,text):self.text=text

    def command(self,op,owner,nonce):
        with self.rec.lock:
            require(len(owner)==36,"TAB")
            if op=="prepare":
                require(not self.active and not self.used and self.available(),"BUSY")
                require(time.monotonic()-self.rec.visible<1.5,"相机未就绪")
                require(not self.path.exists(),"ONCE")
                self.path.mkdir()
                self.active=self.used=True
                self.owner=owner
                self.last=time.monotonic()
                self.text="现场预检中，尚未发送 "+self.action.code
                threading.Thread(target=self.run,daemon=False).start()
                return
            require(self.active and owner==self.owner and not self.accepted,"NOT_OWNER")
            if op=="cancel":
                self.cancelled=True
                self.nonce=None
                return
            require(op=="commit" and self.nonce and secrets.compare_digest(nonce,self.nonce),"NO_APPROVAL")
            self.guard()
            require(time.monotonic()<self.until,"EXPIRED")
            self.accepted=True
            self.nonce=None
            self.text="正在复核状态，请远离运动范围"

    def confirm(self,row):
        with self.rec.lock:
            self.text=self.trial.review(row)
            self.until=time.monotonic()+30
            self.nonce=secrets.token_hex(24)
        while time.monotonic()<self.until:
            self.guard()
            p=self.trial.device.reader
            p.check()
            require(p.inbox.empty(),"UNSOLICITED_INPUT")
            if self.accepted:return True
            time.sleep(.01)
        return False

    def run(self):
        try:
            station.source()
            port.CHECK=CHECK
            self.trial=self.action(LocalPort(),e.REAL,self.path,self.guard,self.confirm,self.note)
            if self.rec.continuous:self.trial.receipt["id"]=self.path.name
            self.trial.run_once()
            self.text=self.trial.result
            log=self.trial.receipt
            if (self.rec.continuous and self.action is Release and log.get("release_written")
                and log["closed"] and not log["reason"] and self.trial.after["torque"]==[0]*6):
                with self.rec.lock:
                    self.rec.released=True
                    self.rec.reason=self.text
                    if getattr(self.rec,"assisted",False):
                        self.text="本次卸力已回读。仅可记录，无归位及恢复操作。"
                        self.used=True
                        self.owner=self.nonce=None
                        self.trial=None  # ①已关闭且回读通过，②仍须独立核验
                        return
                    self.action=Init
                    self.path=self.path.parent/"M2-006-INIT"
                    self.used=self.accepted=self.cancelled=False
                    self.owner=None
                    self.text="⑤ 仅用于已验证折叠起点，预检不会发送归位指令。"
                    self.trial=None
        except Exception as exc:
            self.text=((self.trial.result if self.trial else "") or "状态未确认，保持承托")+" · "+e.rx.problem(exc)
        finally:
            with self.rec.lock:
                self.active=False
                self.nonce=None
                if self.trial and (self.trial.committed or self.trial.receipt["opened"] and not self.trial.receipt["closed"]):
                    self.rec.phase="locked"
                    self.rec.reason="本次会话结束，禁用重连和自动恢复"
