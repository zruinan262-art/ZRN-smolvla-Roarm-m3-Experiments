"""RX06 终止后按原始时间记录生成只读报告。无设备入口，无估算缺失轴或补帧。"""
import csv
import io
import math
from datetime import datetime,timedelta,timezone
from joint import (HERE,ID,REAL,SESSION,DATA,CHECK,SITE,MS,read,put,create,sha,
                   FIELDS,LOAD,TORQUE,require,WIRE)
from permit import PLAN,PERMIT

OUT=SITE/"analysis-001"
KST=timezone(timedelta(hours=9))

def when(ns):
    t=datetime.fromtimestamp(ns//10**9,KST)
    return t.strftime("%Y-%m-%d %H:%M:%S")+f".{ns%10**9//1000:06}"

def collect():
    r=read(DATA/"receiver.json");err=r["serial_errors"][0]
    s=read(OUT/"stats.json");f=read(CHECK/"fragment.json");proof=read(DATA/"rx-proof.json")
    p=read(SESSION/"finished.json");verify=read(SESSION/"handle.json")
    require(p["closed"] and not p["next_phase"] and verify==r and sha(DATA/"receiver.json")==p["receiver_sha256"],"CLOSE")
    require(r["id"]==ID and r["kind"]==REAL and not r["training_eligible"] and r["attempts"]==r["closes"]==1,"SCOPE")
    require(r["completed_writes"]==len(r["requests"])==r["write_calls"]==1 and (DATA/"tx.bin").read_bytes()==WIRE,"WRITES")
    require(not (r["motion_commands"] or r["torque_commands"] or r["accepted"] or r["rx06_pass"] or s["frames"]),"NO_ACCEPT")
    require(r["before"]["com"]=="COM4" and all(r["before"]["audit"]["checks"].values()) and
            r["lines"]["mask"]==0 and r["dcb"]["flags"]==1,"IDENTITY")
    require(sha(DATA/"rx.dpapi")==proof["sealed_sha256"] and f["bytes"]==proof["bytes"]==256 and
            f["raw_sha256"]==r["rx"]["sha256"]==proof["sha256"] and proof["roundtrip_verified"],"PAYLOAD")
    require(not f["valid"] and not f["lf"] and not f["brace_received"] and f["completed_numeric"]["T"]==1051,"PARTIAL")
    require(all((DATA/name).stat().st_size==0 for name in ["T1051.jsonl"]) and
            (OUT/"sync.jsonl").stat().st_size==0 and not list((DATA/"source").iterdir()),"NO_FILL")
    require(sha(PLAN)==read(PERMIT)["plan_sha256"] and sha(PERMIT)==read(SESSION/"begin.json")["permit_sha256"]==
            read(CHECK/"launch.json")["permit_sha256"]==read(DATA/"attempt.json")["permit_sha256"],"PERMIT")
    require(sha(CHECK/"rx08-camera.dll")==read(PLAN)["dll_sha256"] and
            all(sha(HERE/name)==h for name,h in read(PLAN)["files"].items()),"SOURCE")
    req=r["requests"][0]
    require(not req["valid"] and req["rx_ns"] is None and not r["rx06_pass"] and
            r["start_ns"] is None and not r["rx07_complete"] and r["reason"]=="COM_ERROR" and
            err["errors"]==2 and err["rx_pending"]==err["tx_pending"]==0,"STOP")
    origin=req["tx_ns"]
    def rel(ns):return round((ns-origin)/MS,4)
    blocks=r["blocks"]
    require([x["size"] for x in blocks]==[64]*4 and [x["offset"] for x in blocks]==[0,64,128,192],"CHUNKS")
    timeline=[("发起查询",0),("写入完成",rel(req["write_end_ns"]))]
    for i,x in enumerate(blocks):timeline.append((f"收到块 {i+1}",rel(x["rx_ns"])))
    timeline.extend([("驱动报告越限",rel(err["mono_ns"])),("串口关闭",rel(r["close_ns"]))])
    require(all(a[1]<b[1] for a,b in zip(timeline,timeline[1:])),"CHRONOLOGY")
    m=f["completed_numeric"]
    fields=[]
    for j,(letter,load,torque) in enumerate(zip(FIELDS,LOAD,TORQUE),1):
        w=m[letter]; angle=math.pi-w if j==6 else w
        fields.append(dict(axis="J"+str(j),wire_key=letter,wire_rad=w,wire_deg=math.degrees(w),display_rad=angle,
            display_deg=math.degrees(angle),load_raw=m[load],torque_switch=m.get(torque),valid=False,
            label=f["label"],action=None,training_eligible=False))
    proof_view=read(SESSION/"display.json")
    return dict(id=ID,kind=REAL,pause="AFTER_RX06_CLOSED_CE_OVERRUN_RX07_RX08_NOT_STARTED",
       status="RX06_TRUNCATED_UNVERIFIED",open_kst=when(r["opened_utc_ns"]),tx_kst=when(req["tx_utc_ns"]),
       close_kst=when(r["closed_utc_ns"]),handle_ms=(r["close_ns"]-r["open_ns"])/MS,
       initial_quiet_ms=(origin-r["open_ns"])/MS,first_chunk_ms=rel(req["first_byte_ns"]),
       detected_ms=rel(err["mono_ns"]),close_after_error_ms=(r["close_ns"]-err["mono_ns"])/MS,
       timeline_ms=timeline,latency_complete_ms=None,actions=0,physical_sync_ms=None,valid_states=0,training_eligible=False,
       xyz_mm=[m[k] for k in "xyz"],tilt_rad=m["tit"],axes_partial=fields,volts=None,
       rechecked=dict(sha256_sources=len(read(PLAN)["files"]),authorization=True,closed=True,
            ciphertext=True,plaintext_dpapi_readback=True,empty_target_files=True),
       visible_acks_last=proof_view[-1]["visible_acks"],error=err,
       rx_sha256=f["raw_sha256"],missing=f["missing"])

def export(d):
    put(OUT/"diagnostic.json",d)
    buf=io.StringIO()
    w=csv.DictWriter(buf,list(d["axes_partial"][0]))
    w.writeheader();w.writerows(d["axes_partial"])
    create(OUT/"fragment-only.csv",buf.getvalue().encode("utf-8-sig"))
    chart=io.StringIO()
    w=csv.writer(chart)
    w.writerow(["event","offset_from_tx_ms"])
    w.writerows(d["timeline_ms"])
    create(OUT/"events.csv",chart.getvalue().encode("utf-8-sig"))

def report(d):
    table=""
    names=["底座","肩部","肘部","腕俯仰","腕旋转","夹爪"]
    for a,label in zip(d["axes_partial"],names):
        torque="未知" if a["torque_switch"] is None else ("开 · 1" if a["torque_switch"] else "关 · 0")
        table+=f"""<tr><th>{a['axis']}　{label}</th><td>{a['wire_key']}</td>
        <td>{a['wire_rad']:.9f}</td><td>{a['wire_deg']:.4f}°</td><td>{a['load_raw']}</td><td>{torque}</td></tr>"""
    timeline=""
    for i,(event,t) in enumerate(d["timeline_ms"]):
        label=event if not 2<=i<=5 else f"{event} · 64 B"
        tone="warn" if i==6 else ("stop" if i==7 else "")
        timeline+=f"""<div class="event {tone}"><span>{label}</span>
        <div class="track"><i style="width:{100*t/60:.3f}%"></i></div><b>{t:.4f} ms</b></div>"""
    xyz=" / ".join(f"{v:.3f}" for v in d["xyz_mm"])
    page="""<!doctype html><html lang="zh-CN"><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>RX06–08 · 串口诊断记录</title>
<style>
*{box-sizing:border-box}body{background:#edf2f5;color:#172f42;font:15px/1.62 'Microsoft YaHei','Noto Sans CJK SC',sans-serif;margin:0}
header{background:#102c42;color:#e8f4fa}header div,main{width:min(1210px,94%);margin:auto}
header div{display:flex;align-items:center;gap:20px;padding:15px 0;flex-wrap:wrap}
header strong{font-size:18px;color:#8fe2ce}header small{margin-left:auto}
h1{font-size:28px;letter-spacing:.01em;margin:0 0 4px}h2{font-size:18px;margin:0 0 12px}
p{margin:7px 0}main{padding:22px 0 34px}.sub,small{font-size:13px;color:#4b6578}header small{color:#c6dae9}
.warnbox{border-left:4px solid #c14d21;background:#fff4e6;color:#803514;padding:11px 16px;margin:17px 0}
.kpis,.two{display:grid;gap:14px;margin:14px 0}.kpis{grid-template-columns:repeat(4,1fr)}.two{grid-template-columns:1.14fr 1fr}
article,.kpis div{background:white;border:1px solid #d6e1e8;border-radius:10px;padding:17px 19px;min-width:0}
.kpis div{padding:12px 18px}.kpis b{display:block;font-size:21px;font-weight:700;color:#174b66}
.kpis .ok b{color:#006c61}.kpis .fail b,.warn b{color:#a14119}
b,td,code{font-variant-numeric:tabular-nums}td,code,.event b{font-family:Consolas,'DejaVu Sans Mono',monospace}
table{font-size:13px;border-collapse:collapse;width:100%;white-space:nowrap}td,th{padding:9px 6px;text-align:right;border-bottom:1px solid #e1e9ee}
th:first-child{text-align:left}thead th{font-weight:500;background:#f0f6f9;color:#35566b}.scroll{overflow:auto}
.event{display:grid;grid-template-columns:125px auto 101px;gap:9px;align-items:center;margin:9px 0;font-size:13px}
.event b{text-align:right;font-size:13px}.track{height:7px;background:#eff3f6;border-radius:9px}.track i{position:relative;display:block;height:100%;border-radius:9px;background:#b6d8e6}
.track i:after{content:'';position:absolute;width:10px;height:10px;top:-1.5px;right:-3px;background:#246e92;border-radius:100%}
.warn .track i,.warn .track i:after{background:#cb5929}.stop .track i,.stop .track i:after{background:#138174}
.note{background:#ecf5f6;padding:9px 13px;margin:13px 0;font-size:13px}
nav{display:flex;gap:10px 22px;flex-wrap:wrap;margin-top:14px}a{color:#036a77;font-weight:600}code{overflow-wrap:anywhere}
details{margin-top:13px}summary{cursor:pointer;color:#205576;font-weight:600}
@media(max-width:1030px){.two{grid-template-columns:1fr}.kpis{grid-template-columns:1fr 1fr}}
@media(max-width:540px){h1{font-size:21px}.kpis b{font-size:17px}.kpis div,article{padding:11px}.event{grid-template-columns:103px auto 89px;gap:5px;font-size:12px}.event b{font-size:12px}header div{gap:6px}header small{margin:0;width:100%}}
</style>
<header><div><strong>RoArm · M3-S</strong> M1　/　RX06–08 <small>2026-12-18　00:11 KST　 ·　只读诊断　 ·　REAL_STATIC_OBSERVATION</small></div></header>
<main><h1>RX06 收到部分反馈，串口已关闭</h1>
<div class="sub">CP210x　10C4:EA60　 ·　COM4　115200 8N1　 ·　CAM-001　1920 × 1080 MJPG　 ·　ROI (560, 4, 1328, 1055)</div>
<div class="warnbox"><strong>CE_OVERRUN · 0x0002</strong>　收到 4 个 64 字节块，缺少报文结尾。已停止发送。RX07 连续查询与 RX08 同步窗口均未启动。</div>
<div class="kpis"><div class="ok"><small>串口打开 / 成功关闭</small><b>1 / 1 次</b></div>
<div><small>查询 / 运动 / 扭矩控制</small><b>1 / 0 / 0 条</b></div>
<div class="fail"><small>完整应答 / 发出请求</small><b>0 / 1 包</b></div>
<div><small>首个接收块到达</small><b>36.421 ms</b></div></div>
<div class="two"><article><h2>六轴字段 · 来自截断报文，未验证</h2>
<div class="scroll"><table><thead><tr><th>关节</th><th>键</th><th>原值 rad</th><th>角度</th><th>负载</th><th>扭矩</th></tr></thead><tbody>__TABLE__</tbody></table></div>
<div class="note">控制板 XYZ　<b>__XYZ__ mm</b><br>J6 换算开度 π − g　<b>0.010738 rad　/　0.6152°</b></div>
<small>负载为原始读数。电压、温度、电流和逐轴新鲜度均未知。没有连续样本，无法绘制角度变化曲线。</small></article>
<article><h2>主机事件时间线 · 相对发起查询</h2>__TIMELINE__
<div class="note">检测到错误后 <b>1.4212 ms</b> 完成关口。错误时 RX、TX 待处理队列均为 0 B。</div>
<small>完整应答延迟未知。首块到达时间仅代表主机首次读到字节。报文缺失的具体位置和原因无法从本次记录确定。</small></article></div>
<article><h2>同步窗口未启动</h2>
<p>本次只保留实时相机预览。同步图像 0 帧，六轴有效样本 0 包。10 / 25 / 50 ms 均无配对率，频率、抖动、物理同步未知。没有可播放的同步序列。</p>
<p class="sub">无重连，无动作标签。现场安全状态由用户判断，软件关口不能制动。Action Adapter 保持 LOCKED。</p>
<details><summary>查看接收片段的校验和与时间戳</summary>
<p>串口打开 __OPEN__ KST<br>发起查询 __TX__ KST<br>串口关闭 __CLOSE__ KST</p>
<p>256 B 明文片段 SHA-256　<code>__SHA__</code></p>
<p>加密原件仅由当前 Windows 用户解封。已验证哈希和数值字段分隔符，片段不进入有效样本集。</p></details>
<nav><a href="fragment-only.csv">未验证字段 CSV</a><a href="events.csv">时间线 CSV</a><a href="diagnostic.json">诊断 JSON</a><a href="../one-connection/data/receiver.json">关闭凭据</a><a href="stats.json">采集统计</a><a href="report.md">实验报告</a></nav>
</article></main></html>"""
    for k,v in dict(TABLE=table,XYZ=xyz,TIMELINE=timeline,OPEN=d["open_kst"],TX=d["tx_kst"],CLOSE=d["close_kst"],SHA=d["rx_sha256"]).items():
        page=page.replace("__"+k+"__",v)
    create(OUT/"diagnostic.html",page.encode())

if __name__=="__main__":
    d=collect()
    export(d)
    report(d)
    print("RX06 closed, no RX07/RX08 data",d["pause"])
