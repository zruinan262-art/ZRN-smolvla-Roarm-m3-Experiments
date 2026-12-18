"""M2-011. Keep one user-initiated 5 Hz recording per numbered take."""
import json,math,threading,time
from collections import Counter
from record_m2 import e,require
from ball_task import AssistedEpisode
from sync_control import Episode,joint
from layout_roi import XYWH,VERSION

TASKS={f"{2*i+j+1:02d}":dict(color=color,side=side,
       language=f"Put the {color} ball into the {side} basket.",label=zh+"球 → "+("左篮" if j==0 else "右篮"))
       for i,(color,zh) in enumerate(zip(("red","green","blue"),"红绿蓝"))
       for j,side in enumerate(("left","right"))}

LAYOUTS=dict(zip("ABCDEF",("红绿蓝","绿蓝红","蓝红绿","红蓝绿","绿红蓝","蓝绿红")))
SPLITS=dict(A="train",B="train",C="train",D="validation",E="test",F="reserved")
ACTIVE=tuple("ABCDE")

def extract(path,slots,task,limits):
    # Preserve all raw rows. A segment indexes original images, never resamples a gap.
    edges={}
    rejects=Counter()
    motion=[]
    for a,b in zip(slots,slots[1:]):
        i=a["slot"]
        if b["slot"]!=i+1 or any(v["paired_index"] is None for v in (a,b)):
            rejects["missing"]+=1
            continue
        x,y=a["state"]["q"],b["state"]["q"]
        dt=[(b[k]-a[k])/1e6 for k in ("tx_ns","rx_ns")]+[(b["camera"]["camera_ns"]-a["camera"]["camera_ns"])/1e6]
        jump=max(abs(u-v) for u,v in zip(x,y))
        if jump>math.radians(.25):motion.append(i)
        why=[k for k,d in zip(("tx","rx","camera"),dt) if not 150<=d<=250]
        if any(len(q)!=6 or any(not lo-1e-8<=v<=hi+1e-8 for v,(lo,hi) in zip(q,limits)) for q in (x,y)):why.append("urdf")
        if any(round(q[2]*4096/(2*math.pi))<0 for q in (x,y)):why.append("firmware")
        if jump>.20:why.append("jump")
        if why:
            rejects.update(why)
            continue
        edges[i]=dict(kind="DERIVED_ACTION",mode="HUMAN_ASSISTED",training_eligible=False,commanded=False,
            episode=path.name,task_id=task["code"],layout=task.get("layout"),split=task.get("split"),slot=i,to_slot=i+1,q_rad=x,A_rad=y,dt_ms=dt)
    if motion:
        lo=max(slots[0]["slot"],motion[0]-3)
        hi=min(slots[-1]["slot"],motion[-1]+4)
        edges={i:v for i,v in edges.items() if lo<=i<hi}
    else:
        edges={};lo=hi=None
    runs=[]
    for i in edges:
        if not runs or i!=runs[-1][1]:runs.append([i,i+1])
        else:runs[-1][1]+=1
    starts=[i for a,b in runs for i in range(a,b-9)]
    segment=dict(interval=[lo,hi] if motion else None,runs_inclusive=runs,window10_starts=starts,
        source="sync.jsonl",method="first to last joint change >0.25 deg, 3 slots of context; split invalid edges",
        kind="DERIVED_ACTION",training_eligible=False,task=task)
    e.put(path/"segments.json",segment)
    def write(name,items):
        e.create(path/name,''.join(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n' for x in items).encode())
    write("candidates.jsonl",edges.values())
    write("clip.jsonl",(dict(x,segment=n) for n,(a,b) in enumerate(runs) for x in slots[a:b+1]))
    return dict(actions=len(edges),windows10=len(starts),runs=len(runs),motion_span=segment["interval"],
                excluded=dict(rejects),automatic_trim=True,quality_review="pending",training_eligible=False)

class MultiEpisode(AssistedEpisode):
    session_id="M2-011"
    observation_roi=XYWH
    def __init__(self,root,preview):
        super().__init__(root,preview)
        self.root=root
        self.counts=Counter()
        self.matrix={k:Counter() for k in ACTIVE}
        self.index={k:[] for k in ("train","validation","test","failed")}
        self.limits=[x["urdf_limits_rad"] for x in e.read(e.BASE/"runs/M2-007/analysis.json")["axes"]]
        require(len(self.limits)==6,"LIMITS")
        self.receipt_dir=None
        self.released=False
        for f in root.glob("EP-*/outcome.json"):
            out=e.read(f)
            if out.get("layout") in ACTIVE and out["take"]==f.parent.name and out["summary_sha256"]==e.sha(f.parent/"summary.json"):
                self.index_outcome(out)
        self.write_progress()
        self.layout=next((k for k in ACTIVE if len(self.matrix[k])<6),"A")
        self.new_take()
        self.reason="断电后仅预览，需重新核对 J4 和本次卸力状态"

    def bind_web_check(self,digest):
        require(not self.released and self.phase=="ready" and not self.path.exists(),"NOT_IDLE")
        self.receipt_dir=self.root.parent/("WEB-OFF-CHECK-"+self.path.name+"-001")
        self.web_digest=digest
        log=self.verify_source()
        require(0<=time.time_ns()-log["closed_utc_ns"]<600_000_000_000,"STALE_CHECK")
        e.put(self.receipt_dir/"bound.json",dict(take=self.path.name,utc=e.rx.utc(),sha256=digest))
        self.released=True
        self.reason="手机卸力后已核验 · 开始时重新检查六轴"

    @staticmethod
    def preview_abort(log):
        return (log.get("reason") in ("PREVIEW_LOST","PAGE_LOST") and log.get("opened") is False
                and log.get("attempts")==log.get("write_calls")==log.get("tx_bytes")==0
                and log.get("requests")==log.get("serial_errors")==[]
                and log.get("motion_commands")==log.get("torque_commands")==0)

    def can_prepare(self):
        return super().can_prepare() or bool(
            self.phase=="fault" and self.reason in ("PREVIEW_LOST","PAGE_LOST") and self.released
            and self.finished.is_set() and self.trial and self.preview_abort(self.trial.receipt)
            and self.task["take"]==self.path.name and not (self.path/"reserved").exists())

    def resume_preview(self,previous_digest):
        # Only transfer a live session after a pre-open failure, never a serial fault.
        n=int(self.path.name[3:])
        failed=self.root/f"EP-{n-1:06d}"
        prior=self.root/f"EP-{n-2:06d}"
        require(not self.released and self.phase=="ready" and not (failed/"reserved").exists()
                and self.preview_abort(e.read(failed/"session.json")),"NOT_PREOPEN")
        require(e.sha(prior/"session.json")==previous_digest,"PRIOR_CHANGED")
        log=e.read(prior/"session.json")
        require(log["closed"] and log["reason"]=="USER_STOP" and not log["serial_errors"]
                and not log.get("reader_reason") and not log["motion_commands"] and not log["torque_commands"]
                and 0<=time.time_ns()-log["closed_utc_ns"]<600_000_000_000
                and log["requests"] and all(q["valid"] and q["decoded"]["torque"]==[0]*6 for q in log["requests"]),"PRIOR_STATE")
        check=e.read(prior/"task.json")["web_check"]
        require(check==e.read(failed/"task.json")["web_check"] and check.startswith("WEB-OFF-CHECK-EP-")
                and "/" not in check and chr(92) not in check,"SESSION_CHANGED")
        self.receipt_dir=self.root.parent/check
        self.web_digest=e.read(self.receipt_dir/"bound.json")["sha256"]
        self.verify_source()
        e.put(self.receipt_dir/("preview-resume-"+self.path.name+".json"),
              dict(utc=e.rx.utc(),previous_digest=previous_digest,failed=failed.name))
        self.released=True
        self.reason="预览已恢复 · 开始时重新核对六轴"

    def restore_page_review(self,digest):
        # The episode stays interrupted on disk. Restore only its result and replay controls.
        prior=self.root/f"EP-{int(self.path.name[3:])-1:06d}"
        require(not self.released and self.phase=="ready" and e.sha(prior/"session.json")==digest
                and not (prior/"outcome.json").exists(),"NOT_PENDING")
        log=e.read(prior/"session.json")
        summary=e.read(prior/"summary.json")
        task=summary["task"]
        require(log["reason"]==summary["reason"]=="PAGE_LOST" and log["closed"]
                and not log["serial_errors"] and not log.get("reader_reason")
                and not log["motion_commands"] and not log["torque_commands"]
                and log["requests"] and all(q["valid"] and q["decoded"]["torque"]==[0]*6 for q in log["requests"])
                and task["take"]==prior.name and summary["paired"]>0
                and (prior/"review.html").is_file() and e.sha(prior/"rx.bin")==log["raw_sha256"],"NOT_PAGE_LOST")
        self.path=prior
        self.task=task
        self.layout=task["layout"]
        self.report=summary["derived"]
        self.paired=summary["paired"]
        self.phase="saved"
        self.reason="PAGE_LOST"
        self.saved_info=dict(closed=True,seconds=summary["duration_s"],queries=log["accepted"])

    def index_outcome(self,out):
        code,layout=out["code"],out["layout"]
        require(code in TASKS and layout in ACTIVE and out["split"]==SPLITS[layout],"LAYOUT")
        success=out["outcome"]=="成功"
        if success:
            self.matrix[layout][code]+=1
            self.counts[code]+=1
        self.index[out["split"] if success else "failed"].append(out["take"])

    def write_progress(self):
        data=dict(plan="M2-011.1",orientation="从机械臂底座向桌面内部看，左中右",layouts=LAYOUTS,
            splits=SPLITS,tasks=TASKS,success=self.matrix,completed=sum(map(len,self.matrix.values())),
            target=30,episodes=self.index,training_eligible=False)
        path=self.root/"progress.json"
        tmp=path.with_suffix(".pending")
        tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
        tmp.replace(path)

    def verify_source(self):
        d=self.receipt_dir
        require(d is not None and e.sha(d/"session.json")==self.web_digest,"WRONG_RECEIPT")
        log=e.read(d/"session.json")
        require(log["id"]==d.name and log["operator_report"]=="PHONE_WEB_TORQUE_OFF"
                and not log["release_written"] and not log["motion_commands"] and not log["torque_commands"]
                and log["closed"] and log["attempts"]==log["accepted"]==log["write_calls"]==1
                and not any(log[k] for k in ("reason","reader_reason","serial_errors","visual_faults"))
                and not log["rx"]["boot_signature"] and log["before"]["instance_match"]
                and log["requests"][0]["valid"] and e.sha(d/"rx.bin")==log["raw_sha256"],"WEB_CHECK")
        row=joint.status_line((d/"rx.bin").read_bytes(),log["requests"][0]["rx_ns"])
        joint.validate_domain(row)
        require(row["torque"]==[0]*6,"TORQUE_NOT_OFF")
        return log

    def reserve(self):
        require(self.released,"RELEASE_RECORD")
        self.verify_source()
        self.reserve_after_release()

    def new_take(self):
        self.saved_info={}
        number=1+max((int(p.name[3:]) for p in self.root.glob("EP-*") if p.name[3:].isdigit()),default=0)
        self.path=self.root/f"EP-{number:06d}"
        self.task.update(take=self.path.name,plan="M2-011.1",roi_xywh=list(XYWH),roi_version=VERSION,layout=self.layout,order=LAYOUTS[self.layout],split=SPLITS[self.layout],code=None,language=None,target=None,initial=None,grasp=None,
            outcome=None,handling="人工辅助闭合，搬运时夹爪自行保持，人工辅助打开",basket_reference="画面上方为左篮，下方为右篮")
        self.trial=None
        self.cancel=threading.Event()
        self.finished=threading.Event()
        self.check_still=False
        self.end=None
        self.failure=self.reason=""
        self.rows=[]
        self.fresh=self.paired=0
        self.report={}
        self.phase="ready"

    def status(self):
        with self.lock:
            return dict(super().status(),success=dict(self.matrix[self.layout]),progress={k:len(v) for k,v in self.matrix.items()},report=self.report)

    def mark(self,msg):
        with self.lock:
            require(type(msg) is dict and msg.get("take")==self.path.name,"STALE_EPISODE")
            if set(msg) in ({"take","layout"},{"take","layout","code"}):
                layout=msg["layout"]
                code=msg.get("code")
                require(layout in ACTIVE and ("code" not in msg or code in TASKS),"TASK")
                if self.can_prepare() or (self.phase=="saved" and self.task["outcome"] and self.status()["closed"]):
                    self.new_take()
                require(self.phase=="ready","BUSY")
                self.layout=layout
                self.task.update(layout=layout,order=LAYOUTS[layout],split=SPLITS[layout],
                    viewpoint="机械臂底座朝桌面内部，左中右",code=None,language=None,initial=None,color=None,target=None)
                if not code:return
                task=TASKS[code]
                self.task.update(code=code,language=task["language"],target=task["side"]+" basket",color=task["color"],initial="首帧原图")
                return
            require(set(msg)=={"take","outcome"} and msg["outcome"] in ("成功","失败")
                    and self.phase=="saved" and not self.task["outcome"] and self.status()["closed"],"RESULT")
            require(msg["outcome"]=="失败" or (self.paired>0 and self.report.get("motion_span")),"EMPTY")
            code=self.task["code"]
            out=dict(msg,code=code,layout=self.layout,split=SPLITS[self.layout],order=LAYOUTS[self.layout],
                actions=self.report["actions"],windows10=self.report["windows10"],label="DERIVED_ACTION",language=self.task["language"],mode="HUMAN_ASSISTED",source="operator",
                utc=e.rx.utc(),quality_review="pending",training_eligible=False,summary_sha256=e.sha(self.path/"summary.json"))
            if self.reason=="PAGE_LOST":out["interruption"]="PAGE_LOST"
            e.put(self.path/"outcome.json",out)
            self.task["outcome"]=msg["outcome"]
            self.index_outcome(out)
            self.write_progress()

    def command(self,action):
        if action=="start":
            require(self.phase=="ready" and self.task["code"] in TASKS and not self.path.exists(),"SELECT_TASK")
            require(self.released,"需要本轮卸力回读")
            self.task["confirmation_utc"]=e.rx.utc()
            self.task["web_check"]=self.receipt_dir.name
        super().command(action)

    def annotate(self,slots,stats):
        for row in slots:row.update(task_id=self.task["code"],episode=self.path.name,layout=self.layout,split=SPLITS[self.layout])
        self.report=extract(self.path,slots,self.task,self.limits)
        self.report.update(layout=self.layout,split=SPLITS[self.layout],code=self.task["code"],episode=self.path.name)
        stats.update(derived=self.report)
        super().annotate(slots,stats)

def compact_tasks(html):
    keys=''.join(f'<button data-code="{code}" data-name="{code} {v["label"]}" aria-pressed="false" disabled title="{v["language"]}"><i style="background:{dict(red="#d24b50",green="#289266",blue="#3275bc")[v["color"]]}"></i>{code}　{v["label"]} <b>0</b></button>' for code,v in TASKS.items())
    options="".join(f'<option value="{k}" {"disabled" if k=="F" else ""}>{k} · {"、".join(order)}{"（预留）" if k=="F" else ""}</option>' for k,order in LAYOUTS.items())
    block=f"""<section id="taskbar" class="inner">
    <label>布局 <select id="layout" disabled>{options}</select></label>
    <span>从底座向桌内看，按左、中、右摆球</span><b id="matrix"></b>
    <details class="fold" id="taskChoices" open><summary>任务选择 <span id="selectedName">六选一</span></summary>
    <div class="choices">{keys}</div></details>
    <strong id="take"></strong><span id="instruction"></span><span id="score"></span>
    <span id="assessment" hidden>本条结果　<button data-result="成功">成功</button> <button data-result="失败">失败</button></span>
    <span id="markMsg" role="alert"></span><b id="totals"></b></section>"""
    a=html.index('<section id="taskbar"')
    b=html.index('</section>',a)+len('</section>')
    html=html[:a]+block+html[b:]
    # Native disclosures keep all live nodes, IDs and handlers intact.
    a=html.index('<div class="log">',html.index('<main>'))
    b=html.index('<div class="hint" id="risk">',a)
    group=html[a:b]
    for number,title,key in (("04","三维姿态","pose"),("05","设备状态","device"),("06","安全与数据","diagnostics")):
        prefix=f'<section class="card cell"><div class="cap row"><h2><span class="index">{number}</span>{title}</h2>'
        start=group.index(prefix)
        end=group.index("</section>",start)
        body=group[start+len(prefix):end]
        if key=="pose":
            body='<div class="cap row">'+body
        else:
            body=body[body.index('<div class="box">'):]
        tag='<span class="tag warn">未放行</span>' if key=="diagnostics" else ''
        group=group[:start]+f'<details id="{key}Fold" class="card fold"><summary>{title}{tag}</summary>{body}</details>'+group[end+len("</section>"):]
    html=html[:a]+group+html[b:]
    css="""
    .fold>summary{display:flex;align-items:center;gap:8px;padding:8px 12px;cursor:pointer;list-style:none;color:#18485a;font-size:14px;font-weight:650;user-select:none}
    .fold>summary::-webkit-details-marker{display:none}
    .fold>summary::before{content:"";border:5px solid transparent;border-left:7px solid #157a70;border-right:0;transition:transform .15s}
    .fold[open]>summary::before{transform:rotate(90deg)}
    .fold>summary:hover{background:#edf8f6}
    .fold>summary:focus-visible{outline:2px solid #138775;outline-offset:-2px}
    .fold>summary span{margin-left:auto;font-size:12px;font-weight:500}
    #taskbar #taskChoices{flex:1 0 100%;min-width:0}
    #taskChoices>summary{padding:5px 9px;background:#e6f2f1;border-radius:6px}
    #taskChoices[open] .choices{margin-top:5px}
    .log{align-items:start}.log .fold{min-width:0;overflow:hidden}
    .log .fold[open]>summary{border-bottom:1px solid var(--line)}
    #poseFold .cap{min-height:0;padding:3px 8px;justify-content:flex-end}
    #poseFold .scene{height:clamp(210px,28vh,360px)}
    #taskbar .choices{width:100%;display:grid;grid-template-columns:repeat(6,1fr);gap:6px}
    #taskbar .choices button{display:flex;gap:6px;align-items:center;justify-content:center;padding:7px 5px}
    #taskbar .choices button[aria-pressed=true]{background:#145c59;color:white;opacity:1}
    .choices i{width:10px;height:10px;border-radius:50%;flex-shrink:0}.choices b{background:#e5f3ee;color:#14614c;padding:1px 6px;border-radius:6px}
    #totals{margin-left:auto;color:#116658}#instruction{font-weight:600}#markMsg{color:#a63116}
    @media(max-width:940px){#taskbar .choices{grid-template-columns:repeat(3,1fr)}}
    @media(max-width:480px){#taskbar .choices{grid-template-columns:repeat(2,1fr)}}"""
    # Validate the source ROI as before. Apply the task crop only to the displayed image.
    html=html.replace('const [x,y,w,h]=data.roi;', 'const [x,y,w,h]='+json.dumps(XYWH)+';')
    html=html.replace('x+w!==1888','String(data.roi)!=="560,4,1328,1055"').replace('large.strokeRect(...data.roi)','large.strokeRect(x,y,w,h)').replace('正式 ROI','采集 ROI')
    return (html.replace('id="armPanel"' ,'id="armPanel" hidden').replace("</style>",css+"</style>",1).replace("M2-010.1","M2-011.1")
        .replace('if(s.task)ballStatus(s);','if(s.task)multiStatus(s);')
        .replace('if(op==="start"&&staticToken&&!confirm(dragMode?"','if(op==="start"&&staticToken&&!confirm(dragMode?$("layout").selectedOptions[0].textContent+" · "+$("instruction").textContent+"\\n请确认上次卸力后未断电、未复位、未恢复扭矩，现场仍已卸力。若有变化请取消。')
        .replace('"X-Observe":"M2","X-M2-Static":staticToken}}','"X-Observe":"M2","X-M2-Static":staticToken,"X-Take":currentTake,"X-Task":currentCode,"X-Layout":currentLayout}}')
        .replace('① 折叠后卸力。⑤ 禁用。④ 禁用。','仅记录 · 画面上方为左篮，下方为右篮。'))
