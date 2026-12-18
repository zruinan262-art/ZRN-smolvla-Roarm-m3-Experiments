"""复用原中文示教台。实时观察只读，离线回读剥离全部请求与关闭相机入口。"""
import base64
import json
from timeline import HERE, SYN, REAL, need, show_point
from desk import render


def layout():
    text=render().decode()
    for before,after in [
        ("CAM-001 · 单臂拖动示教台 · 只读","RX05 · 静态观测"),
        ("M3S-SMOL-TRAIN-002.7-M1","M1 · RX05"),
        ("单臂拖动示教台","静态观测与同步"),
        ("静态观测 · 仅相机短测保存图像，预览不持续录像","10 Hz × 10 秒 · 仅被动接收 · 姿态为未标定模型估计"),
        ("图像与六轴同步误差","主机到达差 / 物理同步"),
        ("仅到达差 ",""),
        ('p.arrival_ms.toFixed(1)+" ms"', 'p.arrival_ms.toFixed(1)+" ms / 未知"'),
        ("串口未打开。历史 J5、J6 反馈曾异常。打开串口存在复位风险。关闭相机没有机械制动作用。",
         "启动或复位可能引发初始化运动。关闭接收窗口不能让机械臂急停。"),
        ("板端值 · 新鲜度未知","逐轴时刻未知"),
        ('<span id="mode"', '<span aria-live="polite" id="mode"')]:
        need(before in text,"PREVIEW_TEMPLATE")
        text=text.replace(before,after)
    return text


def live():
    text=layout()
    script="""
function linkStatus(obs){
  if(!obs)return;
  if(obs.phase!=="LISTEN")feedback(null);
  const prefix={PREFLIGHT:"准备中",LISTEN:"被动接收",FAULT:"已中止",CLOSING:"正在关闭",CLOSED:"接收结束"};
  const reason={SERVO_COMM_FAILURE:"舵机通信告警",BOOT_SIGNATURE:"启动或复位标记",CHECK_RATED_SUPPLY:"电压异常",
    STATIC_JUMP:"关节突变",ALARM:"设备告警",COM_ERROR_OR_TX_PENDING:"串口异常",OBSERVATION_CANCELLED:"观察已中止"};
  const state=prefix[obs.phase]||"状态未知";
  $("mode").textContent=state+" · "+obs.packets+" 包";
  $("mode").className=obs.phase==="LISTEN"?"tag":"tag warn";
  $("rxrate").textContent=obs.packet_hz==null?state:obs.packet_hz.toFixed(2)+" 包/秒";
  $("comm").textContent=obs.reason?(reason[obs.reason]||"数据异常"):"未知";
  $("risk").textContent=(obs.reason?(reason[obs.reason]||"观察已停止")+"。":"")+
    "仅接收。图像时间为主机读帧返回，关节时间为收齐报文。关闭接收无法机械制动。";
}
"""
    text=text.replace('const headers=',script+'\nconst headers=')
    text=text.replace("if(data.stage===\"STOPPED\")","linkStatus(data.rx05);if(data.stage===\"STOPPED\")")
    text=text.replace('feedback(data.joint);','feedback(data.joint);linkStatus(data.rx05);')
    text=text.replace('feedback(null);\n}\n\nfunction linkStatus', 'feedback(null);$("rxrate").textContent="状态未知";\n}\n\nfunction linkStatus')
    text=text.replace("关闭相机预览","停止观测并关闭相机")
    text=text.replace("if(resp.status===204){","if(resp.status===204){if(data.age>80){feedback(null);linkStatus(data.rx05)}")
    return text.encode()


def playback(summary,states,model,images):
    """每时段只嵌入已核对的图像和对应报文。文件离线可用，无文件系统或设备接口。"""
    sim=summary["kind"]==SYN
    need(summary["kind"] in (SYN,REAL) and not summary["training_eligible"],"SOURCE")
    label="合成演练 · 无实机连接" if sim else "静态记录 · 只读回看"
    text=layout().split('let last=0,lastUpdate=0')[0]
    text=text.replace("connect-src 'self'","connect-src 'none'")
    text=text.replace('本机只读',label).replace('连接相机中',label)
    text=text.replace('<button id="exit">关闭相机预览</button>', '<span class="offline-tag">离线回看</span>')
    text=text.replace('退出预览按 Q 或 Esc　·　时间取自 Windows 读帧返回','← / → 逐帧　·　空格播放或暂停')
    text=text.replace("10 Hz × 10 秒 · 仅被动接收 · 姿态为未标定模型估计","10 Hz × 10 秒 · 单帧核对相机与关节到达时刻")
    text=text.replace("启动或复位可能引发初始化运动。关闭接收窗口不能让机械臂急停。",
        ("演练使用合成画面和虚拟串口历史样本，不含本次现场测量。" if sim else "仅展示本次实际采集，空缺位置不补帧。")+
        "到达差按图像读回减去报文接收时刻计算。无逐轴采样时刻，物理同步未知。")
    text=text.replace("F 盘剩余空间","时序匹配 / 已验证").replace("短测采集 · 10 Hz × 10 秒","图像 / 目标")
    text=text.replace("相机读帧率","图像源帧率").replace("串口接收率","六轴报文率")
    if sim:
        text=text.replace("CAM-001　1920 × 1080 · MJPG","仿真　1920 × 1080").replace("05A3:9230","虚拟相机")
        text=text.replace("正式 ROI","正式 ROI · 仿真").replace("控制板末端","模拟报文末端")
        text=text.replace("主电源 / 板端电压","主电源 / 模拟电压").replace("扭矩开关 J1–J6","模拟扭矩 J1–J6")
        text=text.replace("原始画面","合成画面").replace("逐轴时刻未知","模拟值")
    snippet=(HERE/"scrubber.html").read_text(encoding="utf8")
    text=text.replace('<div class="log">',snippet+'\n<div class="log">')
    view=[]
    for slot in summary["slots"]:
        i,j=slot["slot"],slot["rx_index"]
        point=None if j is None else show_point(states[j],model,summary["packet_hz"],slot["arrival_ms"])
        payload=images.get(i)
        need((payload is None)==(slot["camera_seq"] is None),"FRAME_INDEX")
        view.append(dict(frame=None if payload is None else base64.b64encode(payload).decode(),
                         joint=point,seq=slot["camera_seq"],gap=slot["arrival_ms"],status=slot["status"],
                         grid=slot["grid_ms"],camera_ms=None if payload is None else
                         (slot["camera_ns"]-summary["start_ns"])/1e6,
                         rx_ms=None if j is None else (slot["rx_ns"]-summary["start_ns"])/1e6))
    data=dict(label=label,sim=sim,points=view,rate=summary["packet_hz"],fps=summary["camera_hz"],
              total=len(images),matched=summary["arrival_pairs"],reason=summary["reason"])
    text+='const trace='+json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<","\\u003c")+';\n'
    text+=(HERE/"scrubber.js").read_text(encoding="utf8")+'</script></body></html>'
    need(all(s not in text for s in ("fetch(","navigator.serial","/close","WebSocket(","getUserMedia(")),"OFFLINE_IO")
    return text.encode()
