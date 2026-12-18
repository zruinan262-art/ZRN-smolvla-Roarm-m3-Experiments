"""VLA-M3S-V1 人工标注，仅写观测元数据。"""
import time
from pathlib import Path
from record_m2 import e,require
from sync_control import Episode,Sync
LANG="Put the red ball into the left basket."
STAGES=("接近","抓取","抬升","搬运","释放","撤离")

class BallEpisode(Episode):
    session_id="M2-010"
    def __init__(self,root,preview):
        # 不继承空载会话的卸力回执或重试逻辑。
        Sync.__init__(self,root,preview)
        self.task=dict(id="VLA-M3S-V1",language=LANG,target="left basket",initial=None,
                       events=[],outcome=None,source="operator",clock="host_monotonic_ns")
        self.reason="准备模式 · 未验证夹爪独立使能，未授权实机操作"

    def status(self):
        with self.lock:
            return dict(super().status(),task=dict(self.task,events=list(self.task["events"])))

    def mark(self,msg):
        with self.lock:
            require(type(msg) is dict and len(msg)==1,"TASK_FORMAT")
            name,value=next(iter(msg.items()))
            t=self.task
            now=time.monotonic_ns()
            if name=="initial":
                require(self.phase=="ready" and isinstance(value,str) and 0<len(value.strip())<=80,"INITIAL")
                t["initial"]=value.strip()
            elif name=="stage":
                require(self.phase=="recording" and value in STAGES and not self.cancel.is_set(),"STAGE")
                t["events"].append(dict(stage=value,ns=now))
            else:
                require(name=="outcome" and value in ("成功","失败") and self.phase in ("saved","fault")
                        and t["outcome"] is None and (self.path/"quality.json").is_file(),"OUTCOME")
                receipt=dict(outcome=value,ns=now,source="operator",summary_sha256=e.sha(self.path/"summary.json"))
                e.put(self.path/"outcome.json",receipt)
                t["outcome"]=value

    def command(self,action):
        if action=="start":require(self.task["initial"],"INITIAL")
        super().command(action)

    def annotate(self,slots,stats):
        events=list(self.task["events"])
        good=[r for r in slots if r["paired_index"] is not None]
        run=windows=0
        prev=None
        for row in slots:
            ns=row["rx_ns"]
            row["stage"]=next((m["stage"] for m in reversed(events) if ns and m["ns"]<=ns),None)
            if row["paired_index"] is None:
                prev=None
                continue
            times=(row["tx_ns"],ns,row["camera"]["camera_ns"])
            linked=prev and row["slot"]==prev[0]+1 and all(150_000_000<=b-a<=250_000_000 for a,b in zip(prev[1],times))
            run=run+1 if linked else 0
            windows+=int(run>=10)
            prev=(row["slot"],times)
        coverage={}
        for label in STAGES:
            rows=[x for x in good if x["stage"]==label]
            q=[x["state"]["q"][5] for x in rows]
            coverage[label]=dict(pairs=len(rows),opening_rad=[min(q),max(q)] if q else None,
                torque=sorted({x["state"]["torque"][5] for x in rows}))
        quality=dict(kind=stats["kind"],paired=len(good),planned=len(slots),missing=stats["missing"],
            pair_rate=len(good)/len(slots) if slots else None,hz=stats["hz"],reason=stats["reason"],
            max_gap_ms=max((x["host_gap_ms"] for x in good),default=None),timing_windows_10=windows,
            coverage=coverage,unmarked=sum(x["stage"] is None for x in good),
            outcome_file="outcome.json",grasp_verified=False,training_eligible=False)
        if self.task.get("mode")=="HUMAN_ASSISTED":
            quality.update(mode="HUMAN_ASSISTED",quality_review="pending",assist_events=len(self.task["assistance"]),
                missing_stages=[k for k,v in coverage.items() if not v["pairs"]],action_label=None)
        if "derived" in stats:quality.update(stats["derived"])
        stats.update(task=self.task,quality=quality)
        e.put(self.path/"quality.json",quality)
        e.put(self.path/"task.json",self.task)

def panel(html,script,assisted=False):
    stages="".join(f'<button data-stage="{x}" disabled>{x}</button>' for x in STAGES)
    results="".join(f'<button data-result="{x}" disabled>{x}</button>' for x in ("成功","失败"))
    if assisted:
        assist="".join(f'<button data-assist="{x}" disabled>{x}</button>' for x in ("辅助闭合","辅助保持","辅助打开","停止辅助"))
        html=html.replace("M2-006","M2-010.1").replace("整臂人工拖动示教","人工辅助示教 · 红绿蓝三球 / 两白框 / 黄色皮筋防滚").replace("空载拖动","人工辅助示教").replace("仅空载慢速短距","人工辅助 · 只记录").replace("⑤ 主动归位，仅限已核对的折叠姿态。","⑤ 禁用。").replace("⑤ INIT 归位","⑤ INIT 禁用")
    else:
        box=f"""<section class="inner" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:12px">
    <b>VLA-M3S-V1 · {LANG}　目标为左篮</b>
    <input id="ballPos" maxlength="80" placeholder="红球起点，如桌面右前方"><button id="ballSet">登记起点</button>
    {stages}{results}<span id="ballInfo"></span><span id="markMsg"></span></section>"""
    if assisted:
        css=Path(__file__).with_name("compact.css").read_text(encoding="utf8")
        html=html.replace('</style>',css+'</style>',1)
        html=html.replace('<span class="id">M2-002</span>','<span class="id">M2-010.1</span>')
        html=html.replace("M2-004 · 单次现场卸力","人工辅助").replace("M2-010.1 · 人工辅助示教","人工辅助")
        html=html.replace("查看三维轨迹","三维轨迹").replace("图像与关节同步回看","同步回看")
        html=html.replace("③ 停止并保存","③ 停止保存")
        a=html.index('<button disabled id="release">')
        b=html.index('<button disabled id="restore">',a)
        release,record=html[a:b].split('<button id="start"',1)
        html=html[:a]+html[b:]
        html=html.replace('<button id="prepareOff"',release+'<button id="prepareOff"')
        html=html.replace('<b id="gate">','<button id="start"'+record+'<b id="gate">')
        html=html.replace('<button id="exit"', '<span id="mode" class="tag">连接中</span><button id="exit"')
        html=html.replace('<span id="mode" class="tag warn" role="status">连接相机中</span>', '')
        box=f"""<section id="taskbar" class="inner">
        <b title="{LANG}">红球 → 左篮</b>
        <span id="originInput"><input id="ballPos" maxlength="80" placeholder="红球初始位置"> <button id="ballSet">登记起点</button></span>
        <span id="ballInfo"></span><span id="markMsg" role="status"></span>
        <button id="rearm" hidden disabled>画面已静止 · 重新准备（不连接）</button>
        <details id="optionalMarks" hidden><summary>可选标记</summary>{stages}{assist}</details>
        <span id="assessment" hidden><label>夹持 <select id="grasp"><option value="">请选择</option><option>自然夹持</option><option>人工辅助夹持</option><option>抓取失败</option></select></label>　任务 {results}</span></section>"""
        html=html.replace('<main>',box+'<main>',1)
        box=""
    return (html.replace('<section class="inner" id="session">',box+'<section class="inner" id="session">')
            .replace("M2-006","M2-010").replace("空载拖动","红球抓放准备").replace("整臂人工拖动示教","红球放入左篮")
            .replace('id="armPanel"','id="armPanel"' if assisted else 'id="armPanel" style="display:none"')
            .replace("refresh();poll();",script+"\nrefresh();poll();")
            .replace('$("stop").disabled=busy||!active;', 'if(s.task)ballStatus(s);$("stop").disabled=busy||!active;'))

class AssistedEpisode(BallEpisode):
    session_id="M2-010.1"
    assisted=True

    def __init__(self,root,preview):
        super().__init__(root,preview)
        self.task.update(mode="HUMAN_ASSISTED",scene=dict(balls=["red","green","blue"],
            baskets=["white left","white right"],anti_roll="yellow rubber bands"),
            assistance=[],grasp=None,training_eligible=False,quality_review="pending",
            candidate_label="DERIVED_ACTION",candidate_definition="q(t+1), contiguous valid only; not commanded")
        if self.phase=="ready":
            self.reason="人工辅助 · 等待本轮现场卸力回读"

    def restore_saved(self):
        # 已保存场次只恢复回看和人工结果登记，不复用设备连接。
        self.path=self.path.with_name("M2-010.1-R2")
        summary=e.read(self.path/"summary.json")
        log=e.read(self.path/"session.json")
        require(log["closed"] and log["reason"]=="USER_STOP" and not summary["reason"]
                and summary["task"]["take"]==self.path.name and (self.path/"review.html").is_file(),"NOT_SAVED")
        self.task=summary["task"]
        if (self.path/"outcome.json").exists():
            outcome=e.read(self.path/"outcome.json")
            self.task.update(grasp=outcome["grasp"],outcome=outcome["outcome"])
        self.phase="saved"
        self.paired=summary["paired"]
        self.reason="串口已关闭，反馈已停止"
        self.saved_info=dict(closed=True,seconds=summary["duration_s"],queries=log["accepted"])

    def resume_unused_recording(self):
        # 仅针对本次①成功后被 finally 误锁且②从未使用的现场会话。
        root=self.path.parent.parent
        self.verify_release()
        e.put(root/"recording-resumed.json",dict(utc=e.rx.utc(),receipt=e.sha(root/"M2-010.1-OFF/session.json"),queries=0))
        self.task["initial"]="红球起点，桌面左前方"
        self.released=True
        self.reason="已保留本轮①回读和红球起点"

    def verify_release(self):
        root=self.path.parent.parent
        off=root/"M2-010.1-OFF"
        require(self.phase=="ready" and not self.path.exists() and self.trial is None,"ALREADY_USED")
        require(e.sha(off/"session.json")=="8fdc3063cac6fa2c6e49124313daefed48222bc3fb238f66a4ecb551d9eacb0d"
                and e.sha(off/"raw.bin")=="3e9ee86ce3893ccf5b9ef1c34747952eae3f4f289ef2fb660ecef868366d6e40","WRONG_RECEIPT")
        d=e.read(off/"session.json")
        require(d["closed"] and not d["reason"] and not d["serial_errors"] and d["release_written"]
                and d["post"]["decoded"]["torque"]==[0]*6,"RELEASE_RECORD")

    @staticmethod
    def preopen_abort(log):
        return (log.get("reason")=="VISUAL_CHANGE" and log.get("opened") is False
                and log.get("attempts")==0 and log.get("requests")==[] and log.get("serial_errors")==[]
                and log.get("motion_commands")==log.get("torque_commands")==0)

    def prepare_r1(self,after_visual=False):
        prior=self.path
        self.path=prior.with_name("M2-010.1-R1")
        if after_visual:
            require(e.sha(self.path/"session.json")=="396f80cee2390bf2e08c927b2d5284ae1a45d18870a508160a3c0c59ce5c7c82"
                    and self.preopen_abort(e.read(self.path/"session.json")) and not (self.path/"reserved").exists(),"NOT_PREOPEN")
            self.path=prior.with_name("M2-010.1-R2")
        require(self.trial is None and not self.path.exists(),"ALREADY_USED")
        require(e.sha(prior/"session.json")=="9e3af13a52c52906baaceaae05a3316566d854326fcfdf243b755eb6cd44add1"
                and e.sha(prior/"summary.json")=="f74cb185a5a516536d928e951918ccb3d9e357c26aeba01db8b6dd88156fc87d","SESSION_MISMATCH")
        log=e.read(prior/"session.json")
        stats=e.read(prior/"summary.json")
        require(log["reason"]=="PAGE_LOST" and log["closed"] and not log["serial_errors"] and not log["reader_reason"]
                and log["raw_sha256"]==e.sha(prior/"rx.bin") and stats["changes"]==0
                and all(r["valid"] and r["decoded"]["torque"]==[0]*6 for r in log["requests"]),"PREVIOUS_TRIAL")
        self.phase="ready"
        self.verify_release()
        self.task.update(initial=stats["task"]["initial"],take=self.path.name)
        self.released=True
        self.reason="仅人工点击②后重新核验。录制中保持本页可见。"

    def reserve(self):
        if self.task.get("take"):
            require(e.sha(self.path.parent.parent/"M2-010.1-OFF/session.json")=="8fdc3063cac6fa2c6e49124313daefed48222bc3fb238f66a4ecb551d9eacb0d","WRONG_RECEIPT")
        super().reserve()

    def can_prepare(self):
        return bool(self.phase=="fault" and self.reason=="VISUAL_CHANGE" and self.released
                    and self.task.get("take")==self.path.name and self.finished.is_set()
                    and self.trial and self.preopen_abort(self.trial.receipt)
                    and not (self.path/"reserved").exists())

    def status(self):
        with self.lock:
            return {**super().status(),"can_prepare":self.can_prepare(),**getattr(self,"saved_info",{})}

    def mark(self,msg):
        with self.lock:
            if msg=={"prepare":self.path.name}:
                require(self.can_prepare() and self.preopen_abort(e.read(self.path/"session.json")),"NOT_PREOPEN")
                n=int(self.path.name.rsplit("-R",1)[1])+1
                dest=self.path.with_name(f"M2-010.1-R{n}")
                require(not dest.exists(),"ALREADY_USED")
                self.path=dest
                self.trial=None
                self.check_still=False
                self.cancel.clear()
                self.finished.clear()
                self.end=None
                self.failure=""
                self.fresh=0
                self.task.update(take=dest.name,events=[],assistance=[])
                self.reason="请核对现场静止后，手动点击②"
                self.phase="ready"
                try:self.verify_release()
                except Exception:
                    self.phase="locked"
                    raise
                return
            if type(msg) is dict and set(msg)=={"assist"}:
                require(self.phase=="recording" and not self.cancel.is_set() and msg["assist"] in ("辅助闭合","辅助打开","辅助保持","停止辅助"),"ASSIST")
                self.task["assistance"].append(dict(ns=time.monotonic_ns(),event=msg["assist"]))
                return
            if type(msg) is dict and "outcome" in msg:
                require(set(msg)=={"outcome","grasp"} and msg["grasp"] in ("自然夹持","人工辅助夹持","抓取失败")
                        and msg["outcome"] in ("成功","失败") and self.phase in ("saved","fault")
                        and self.task["outcome"] is None and (self.path/"quality.json").is_file(),"RESULT")
                require(msg["grasp"]!="抓取失败" or msg["outcome"]=="失败","CONFLICT")
                receipt=dict(msg,mode="HUMAN_ASSISTED",ns=time.monotonic_ns(),source="operator",
                    training_eligible=False,quality_review="pending",summary_sha256=e.sha(self.path/"summary.json"))
                e.put(self.path/"outcome.json",receipt)
                self.task.update(msg)
                return
            super().mark(msg)

    def annotate(self,slots,stats):
        for row in slots:
            ns=row["rx_ns"]
            row["mode"]="HUMAN_ASSISTED"
            row["assist_event"]=next((m["event"] for m in reversed(self.task["assistance"]) if ns and m["ns"]<=ns),None)
        super().annotate(slots,stats)
