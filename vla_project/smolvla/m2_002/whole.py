"""M2-002 整臂观测。复用 M2-001 的记录、图像和回看。M2-004 仅现场单次卸力，独立于采集。"""
import sys,os,time,secrets
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent/"m2_001"))
import station_m2 as station
import record_m2
from record_m2 import Recorder,MS,e
from feed_m2 import Feed
from buttons import CameraLog
from ball_task import BallEpisode, AssistedEpisode, panel as task_panel
from sync_control import Sync,DragSync,Episode
from multi_task import MultiEpisode,compact_tasks
from release_once import Onsite,Init,Release
ROOT=e.BASE/"runs/M2-002"
station.ROOT=record_m2.ROOT=ROOT

class WholeRecorder(Recorder):
    experiment_id="M3S-SMOL-TRAIN-002.7-M2-002"

    def __init__(self,ready=None,clock=time.monotonic_ns,base=ROOT/"episodes"):
        super().__init__(base,ready,clock)
    def poll(self):
        # 无论网页是否继续轮询，信号过期只锁存记录故障，不调用任何恢复动作。
        with self.lock:
            if self.phase!="recording":return
            now=self.clock()
            last_rx=self.requests[-1]["rx_ns"] if self.requests else self.start
            last_cam=self.frames[-1]["camera_ns"] if self.frames else self.start
            try:
                healthy=self.ready()
            except Exception:
                healthy=False
            if not healthy:self.stop("SOURCE_STOPPED")
            elif now-last_rx>450*MS:self.stop("FEEDBACK_TIMEOUT")
            elif now-last_cam>300*MS:self.stop("CAMERA_TIMEOUT")
            elif now>=self.start+25*200*MS:self.stop()

release_panel="""<section class="inner" id="armPanel">
<div><b>M2-004-UI-002 · 现场操作</b>　打开 COM4 可能复位。① 会触发整臂折叠及夹爪动作，随后卸力。请先清空运动范围，避免手扶，确认防坠和急停就绪。
<div id="offResult" role="status">连接中</div>
<label id="ackArea" hidden><input type="checkbox" id="clearArea" autocomplete="off">我在现场，已核对起点及预计动作，空载、无告警，无人或障碍物处于运动范围内，防坠与急停就绪</label></div>
<button id="prepareOff" disabled>连接并预检</button><button id="cancelOff" hidden>取消预检</button>
</section>"""

def page():
    html=station.page().decode()
    html=html.split("// 仅修改本次记录")[0]+(HERE/"buttons.js").read_text(encoding="utf8")+"</script></body></html>"
    html=html.replace('<button id="start"', '<button disabled id="release">① 折叠并卸力</button><button id="start"',1)
    html=html.replace('>开始记录<','>② 开始记录<').replace('>停止记录<','>③ 停止并保存</button><button disabled id="restore">④ 恢复扭矩 · 未启用<')
    html=html.replace("M2-001","M2-002").replace("空载人工拖动示教","整臂人工拖动示教").replace(" · 只读</title>"," · 操作台 · M2-004-UI-002</title>")
    html=html.replace("等待现场确认及独立授权","正在连接记录服务").replace("当前仅预览 · 请勿卸力或拖动","扭矩联锁生效 · 请勿拖动")
    html=html.replace("最长 5 秒 · 主机配对 ≤100 ms","记录与扭矩独立 · 请勿拖动").replace('data.count+" / 25 组"','data.count+" 帧"')
    html=html.replace('id="save" disabled','id="save" hidden disabled').replace('id="discard" disabled','id="discard" hidden disabled')
    html=html[:html.index('if(data.stage==="PREVIEW"){')]+html[html.index('$("free").textContent='):]
    html=html.replace("仅记录 · 无控制","M2-004 · 单次现场卸力").replace("本页不能卸力、运动或执行轨迹。","① 可触发实际定位及卸力。④ 未启用。").replace("</section>","</section>"+release_panel,1)
    html=html.replace("停止记录不会恢复扭矩，也不能替代物理急停。","停止、超时或断联均不会发送恢复指令。软件无法防止下坠，板端复位行为未验证。")
    html=html.replace("</style>",""".lead{align-items:flex-start}.lead .tools{display:flex;flex-wrap:wrap;gap:7px}
    #release:enabled{background:#af2c17;color:white;font-weight:bold}#armPanel{background:#fff4e3;color:#633509;padding:10px 14px;line-height:1.65;font-size:14px;flex-wrap:wrap}
    #armPanel>div{flex:1;min-width:260px}#offResult{font-weight:bold}#armPanel button[hidden]{display:none}
    #session{background:#fff1e8;color:#812c12}#gate{white-space:nowrap}</style>""")
    return html.encode()

def drag_page(html):
    return (html.replace("M2-004-UI-002","M2-005")
        .replace("① 折叠并卸力</button>", '① 折叠并卸力 · 已使用</button><button disabled id="init">⑤ INIT 归位</button>')
        .replace("M2-004 · 单次现场卸力","M2-005 · ① 已卸力过，当前状态待核对")
        .replace("① 可触发实际定位及卸力。④ 未启用。","④ 禁用，无法排除追向旧目标。⑤ 会主动运动。")
        .replace("① 会触发整臂折叠及夹爪动作，随后卸力。","⑤ Web INIT 会主动展开整臂并移动夹爪。仅允许已记录的折叠起点。确认无过热、过流、过压，预检只读。")
        .replace("连接并预检","⑤ INIT 连接并预检")
        .replace("记录与扭矩独立 · 请勿拖动","5 Hz · 最长 20 秒 · 录制与归位互斥")
        .replace('"/onsite/"','"/init/"')
        .replace("① 已就绪","⑤ INIT 已就绪")
        .replace('$("release")','$("init")'))

class SyncRequest(station.Request):
    def end_headers(self):
        self.send_header("Content-Security-Policy","frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        super().end_headers()

    def do_GET(self):
        if self.path!="/status":return super().do_GET()
        if not self.allowed() or self.headers.get("X-Observe")!="M2":return self.reply(403)
        ui=self.server.panel
        with ui.rec.lock:
            data=ui.rec.status()
            if isinstance(ui.rec,MultiEpisode):data["panel_id"]=ui.panel_id
            data["off"]=ui.onsite.snapshot(self.headers.get("X-Tab",""),self.headers.get("X-Visible")=="1")
        self.reply(200,station.json.dumps(data).encode(),"application/json")

    def do_POST(self):
        rec=self.server.panel.rec
        onsite=self.server.panel.onsite
        if isinstance(rec,BallEpisode):
            if self.path=="/task":
                if (not self.allowed() or self.headers.get("Origin")!="http://"+self.server.panel.address
                    or self.headers.get("X-M2-Static")!=rec.token or self.headers.get("X-Observe")!="M2"
                    or self.headers.get("Content-Type")!="application/json" or "Transfer-Encoding" in self.headers):
                    return self.reply(403)
                try:
                    n=int(self.headers.get("Content-Length","0"))
                    if not 0<n<=1024:return self.reply(400)
                    rec.mark(station.json.loads(self.rfile.read(n)))
                except (ValueError,RuntimeError,OSError,TypeError):return self.reply(409)
                return self.reply(200)
            if isinstance(rec,MultiEpisode) and self.path not in ("/start","/stop","/exit"):return self.reply(403)
            if self.path not in ("/start","/stop","/exit"):
                if not isinstance(rec,AssistedEpisode) or not self.path.startswith("/onsite/"):return self.reply(403)
        prefix="/init/" if onsite.action is Init else "/onsite/"
        if self.path in (prefix+"prepare",prefix+"commit",prefix+"cancel"):
            if (not self.allowed() or self.headers.get("Origin")!="http://"+self.server.panel.address
                or self.headers.get("Sec-Fetch-Site")!="same-origin" or self.headers.get("X-M2-Static")!=rec.token
                or self.headers.get("Content-Length","0")!="0" or "Transfer-Encoding" in self.headers):
                return self.reply(403)
            if self.path==prefix+"commit" and self.headers.get("X-Onsite")!="checked":
                return self.reply(403)
            try:
                with rec.lock:
                    if (prefix=="/init/")!=(onsite.action is Init):return self.reply(409)
                    onsite.command(self.path.split("/")[-1],self.headers.get("X-Tab",""),self.headers.get("X-Nonce",""))
            except (OSError,RuntimeError,ValueError,TypeError):return self.reply(409)
            return self.reply(200)
        # 旧页面的仅相机录制按钮绝不能启动串口。操作令牌只给当前页面。
        if self.path=="/start" and self.headers.get("X-M2-Static")!=rec.token:
            return self.reply(403)
        if self.path not in ("/start","/stop","/exit"):return self.reply(403)
        with rec.lock:
            if isinstance(rec,MultiEpisode) and self.path=="/start":
                if self.headers.get("X-Layout")!=rec.layout or self.headers.get("X-Task")!=rec.task["code"] or self.headers.get("X-Take")!=rec.task["take"]:return self.reply(409)
            if onsite.active:return self.reply(409)
            super().do_POST()

class WholePanel(station.Panel):
    def __init__(self,rec,feed,port=0):
        super().__init__(rec,feed,port)
        self.html=page()
        if isinstance(rec,Sync):
            self.onsite=Onsite(rec,ROOT.parent,Init if rec.drag and not rec.continuous else Release)
            if rec.continuous:
                if isinstance(rec,AssistedEpisode):
                    self.onsite=Onsite(rec,rec.path.parent.parent,Release)
                    if rec.released or rec.phase=="saved":
                        self.onsite.used=True
                        self.onsite.text="① 已完成 · ② 将重新核验六轴状态 · 禁止重复卸力"
                    elif self.onsite.path.exists():
                        rec.phase="locked"
                        rec.reason="本轮现场操作已使用，禁止自动重连"
                elif isinstance(rec,BallEpisode):
                    self.onsite.used=True
                elif rec.released:
                    self.onsite.action=Init
                    self.onsite.path=ROOT.parent/"M2-006-INIT"
                    self.onsite.text="已保留①记录。⑤ 仅限已验证折叠姿态。"
                elif self.onsite.path.exists() or (ROOT.parent/"M2-006-INIT").exists():
                    rec.phase="locked"
                    rec.reason="本轮现场会话已使用，禁止自动重连"
                html=self.html.decode().replace("M2-004-UI-002","M2-006")
                html=html.replace("④ 恢复扭矩 · 未启用<",'④ 恢复扭矩 · 未启用</button><button disabled id="init">⑤ INIT 归位<')
                html=html.replace("M2-004 · 单次现场卸力","M2-006 · 空载拖动").replace("① 可触发实际定位及卸力。④ 未启用。","① 折叠后卸力。⑤ 主动归位，仅限已核对的折叠姿态。④ 禁用。")
                html=html.replace("记录与扭矩独立 · 请勿拖动","5 Hz · ③ 停止并保存 · 无自动归位").replace("最长 20 秒","至点击停止")
                if isinstance(rec,MultiEpisode):
                    self.panel_id=secrets.token_hex(12)
                    html=compact_tasks(task_panel(html,(HERE/"multi_task.js").read_text(encoding="utf8"),True)).replace("__PANEL_ID__",self.panel_id)
                elif isinstance(rec,BallEpisode):html=task_panel(html,(HERE/"ball_task.js").read_text(encoding="utf8"),isinstance(rec,AssistedEpisode))
                self.html=html.encode()
            elif rec.drag:
                if self.onsite.path.exists():
                    rec.phase="locked"
                    rec.reason="INIT 会话已使用，需现场核对设备状态"
                self.html=drag_page(self.html.decode()).encode()
            self.srv.RequestHandlerClass=SyncRequest
            self.html=self.html.replace(b"__STATIC_TOKEN__",rec.token.encode())
            if not isinstance(rec,AssistedEpisode):self.html=self.html.replace("② 开始记录".encode(),"② 连接并同步记录".encode())
        self.srv.service_actions=rec.poll
    def read(self,shown,visible):
        if isinstance(self.rec,CameraLog):self.rec.last_client=time.monotonic()
        try:
            meta,frame=super().read(shown,visible)
            if isinstance(self.rec,Sync):self.rec.decorate(meta,visible)
            if isinstance(self.rec,DragSync) and self.onsite.active:meta["port"]="COM4 预检中"
            return meta,frame
        except Exception:
            self.rec.on_source_error("PREVIEW_LOST")
            raise

def observation_panel(ready,read_preview):
    # 仅供未来已独立验收的观测源在同进程中接入。网页无法提供 ready。
    rec=WholeRecorder(ready)
    feed=Feed(rec,read_preview)
    return WholePanel(rec,feed.read),feed

if __name__=="__main__":
    if not (os.name=="nt" and sys.flags.isolated and len(sys.argv)==1):raise SystemExit(2)
    station.source()
    ui=WholePanel(Sync(ROOT),station.preview_only,55907)
    with ui.srv:
        print(ui.address,flush=True)
        os.startfile("http://"+ui.address+"/")
        ui.srv.serve_forever(poll_interval=.05)
