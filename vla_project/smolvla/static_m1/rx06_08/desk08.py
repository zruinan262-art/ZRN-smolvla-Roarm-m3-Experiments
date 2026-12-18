"""在已验证的中文只读界面中展示查询、原始负载和主机配对。没有机械臂控制入口。"""
import base64
import json
from joint import HERE,M1,Model,REAL,need
from pair import point
from desk import render

def base():
    page=render().decode()
    for a,b in [
        ("M3S-SMOL-TRAIN-002.7-M1","M1 · RX06–08"),
        ("单臂拖动示教台","六轴静态观测与视觉同步"),
        ("静态观测 · 仅相机短测保存图像，预览不持续录像","CAM-001 · 单次状态查询通过后联合采样 10 秒 · 10 Hz"),
        ("串口接收率","状态应答频率"),("图像与六轴同步误差","主机到达差 / 物理同步"),
        ("真实配对 / 动作标签<strong>0 / 0","主机配对 / 动作标签<strong id=\"pairs\">0 / 0"),
        ("示教帧数<strong>0","状态查询 / 上限<strong id=\"queries\">0 / 101"),
        ("机械臂指令 0 条","运动及扭矩指令 0 条"),
        ('<div class="line">扭矩开关','<div class="line">负载 J1–J6<strong id="loads">未知</strong></div><div class="line">扭矩开关'),
        ('function feedback(p){','function feedback(p){\n $("loads").textContent=p?.loads?.join(" / ")||"未知";'),
        ('"开度角 "+val[5].textContent','"开度 "+val[5].textContent+" · 线值 "+(p.wire_rad[5]*180/Math.PI).toFixed(2)+"°"'),
        ('"未知 / "+(p.volts','"现场确认 / "+(p.volts'),
        ('p.rx_hz.toFixed(2)+" FPS"','p.rx_hz.toFixed(2)+" Hz"'),
        ('"仅到达差 "+p.arrival_ms.toFixed(1)+" ms"','p.arrival_ms.toFixed(2)+" ms / 未知"'),
        ('<style>','<style>.scene .empty[hidden]{display:none}#loads{font-variant-numeric:tabular-nums}#mode{font-size:12px}.axis b{white-space:nowrap}'),
        ("串口未打开。历史 J5、J6 反馈曾异常。打开串口存在复位风险。关闭相机没有机械制动作用。",
         "只请求状态。开口可能引起复位和初始化运动。关闭软件无法机械制动。")]:
        need(a in page,"DESK_TEMPLATE "+a)
        page=page.replace(a,b)
    return page

def live():
    page=base().replace("关闭相机预览","停止观测并关闭预览")
    js="""
function status08(s){
 if(!s)return;
 const phase=({"PREFLIGHT":"核对 COM4","STARTUP":"开口观察","RX06":"单次查询","RX07+08":"联合采样","CLOSED":"串口已关闭","FAULT":"已中止","PRECHECK":"准备中"})[s.phase]||s.phase;
 $("queries").textContent=s.calls+" / 101";
 $("pairs").textContent=s.matched+" / 0";
 $("mode").textContent=phase+" · "+s.valid+" 包";
 $("mode").className=s.reason?"tag warn":"tag";
 $("counterName").textContent="联合采集 · 10 秒";
 $("rxrate").textContent=s.hz==null?"待测":s.hz.toFixed(2)+" Hz";
 if(s.phase==="FAULT"||s.phase==="CLOSED"){
   feedback(null);
   $("proof").textContent="采样结束";
   $("rxrate").textContent=s.hz==null?"未知":s.hz.toFixed(2)+" Hz";
   $("sync").textContent=s.gap==null?"未知":s.gap.toFixed(2)+" ms / 未知";
   $("risk").textContent=s.reason?"停止查询 · "+s.reason+"。请在安全位置检查现场，关闭程序无法制动。":"接收结束，保留相机预览。显示最近一次主机到达差，历史角度请查看只读回放。";
   $("risk").style.color=s.reason?"#a02012":"#195958";
 }
}
"""
    page=page.replace("const headers=",js+"\nconst headers=").replace(
        'feedback(data.joint);','feedback(data.joint);status08(data.rx08);').replace(
        'if(data.stage==="STOPPED")','status08(data.rx08);if(data.stage==="STOPPED")').replace(
        '95-(performance.now()', '45-(performance.now()')
    return page.encode()

def replay(stats,slots,folder,model):
    # 复用 RX05 的逐帧控件，仅展示这一轮真实存在的帧。全缺时提供明确的状态页。
    page=base().split('let last=0,lastUpdate=0')[0].replace("connect-src 'self'","connect-src 'none'")
    label="实测记录 · 离线回看" if stats["kind"]==REAL else "合成测试 · 离线检查"
    page=page.replace('本机只读',label).replace('连接相机中',label)
    page=page.replace('<button id="exit">关闭相机预览</button>',"<span class='tag'>只读</span>")
    page=page.replace('退出预览按 Q 或 Esc　·　时间取自 Windows 读帧返回','← → 逐帧　·　空格播放和暂停')
    page=page.replace("F 盘剩余空间","10 / 25 / 50 ms 配对数").replace("短测采集 · 10 Hz × 10 秒","实际图像 / 计划")
    page=page.replace("只请求状态。开口可能引起复位和初始化运动。关闭软件无法机械制动。",
                      "静态观测。按同一时段内的图像到达时刻减去完整应答读回时刻计算。无逐轴采样和曝光时间。缺失数据留空。")
    track=(M1/"rx05/scrubber.html").read_text()
    track=track.replace("主机到达差 · 100 个采样时段","主机到达差 · 100 个计划时段")
    page=page.replace('<div class="log">',track+'<div class="log">')
    script=(M1/"rx05/scrubber.js").read_text()
    script=script.replace('const noData={','const noData={NOT_OBSERVED:"未执行",NO_RESPONSE:"无有效应答",OUTSIDE_SLOT:"跨时段",')
    script=script.replace('trace.matched+" / 0"','trace.counts.join(" / ")')
    script=script.replace('if(d.joint){','if(d.joint){')
    script=script.replace('moveTo(trace.sim?49:0);','moveTo(trace.begin);')
    script=script.replace('trace.reason?" · 提前停止":""','trace.reason?" · "+trace.reason:""')
    script=script.replace('+" 包/秒"','+" Hz"')
    points=[]
    for s in slots:
        a=s["camera"]
        r=s["state"]
        im=(folder/s["image"]).read_bytes() if a else None
        points.append(dict(seq=None if not a else a["seq"],gap=s["host_gap_ms"],grid=s["camera_grid_ms"],
            status=s["status"],frame=None if not im else base64.b64encode(im).decode(),
            joint=None if not r else point(r,model,stats["rx_hz"],s["host_gap_ms"]),
            camera_ms=None if not a else (a["camera_ns"]-stats["start_ns"])/1e6,
            rx_ms=None if not s["rx_ns"] else (s["rx_ns"]-stats["start_ns"])/1e6))
    if not points:
        return ('<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><title>RX06</title><h1>'+label+
                '</h1><p>未进入 RX07 和 RX08。没有同步帧可播放。</p><p>停止原因 '+str(stats["reason"])+
                '</p><p>状态请求 '+str(stats["queries"])+' 次，运动及扭矩指令均为零。</p></html>').encode()
    trace=dict(sim=stats["kind"]!=REAL,points=points,rate=stats["rx_hz"],fps=stats["source_hz"],
               label=label,total=stats["frames"],counts=[stats["pairs"][str(n)] for n in (10,25,50)],
               reason=stats["reason"],begin=next((i for i,v in enumerate(points) if v["joint"]),0))
    page+='const trace='+json.dumps(trace,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace("<","\\u003c")+';\n'
    page+='$("pairs").textContent=trace.counts[2]+" / 0";$("queries").textContent="'+str(stats["queries"])+' / 101";\n'
    page+=script+'</script></body></html>'
    need(not any(s in page for s in ("fetch(","navigator.serial","/close","WebSocket(","getUserMedia(")),"OFFLINE")
    return page.encode("utf8")
