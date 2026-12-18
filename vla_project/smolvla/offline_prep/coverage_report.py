"""001.1 人工示教证据覆盖图。只换算时间坐标，不伪造观测或动作。"""
from datetime import datetime, timezone, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

from common import DEMO, SECOND, NS, OUT, LOCK, read, records, write
from audit import kst, nearest, stat


def evidence():
    frames = records(DEMO/"frames.jsonl")
    states = records(DEMO/"states.jsonl")
    buttons = read(DEMO/"review/button-analysis.json")
    predictions = read(DEMO/"review/model-comparison.json")["samples"]
    audit = read(OUT/"audit.json")["sessions"][0]
    cam_ns = np.array([f["camera"]["monotonic_ns"] for f in frames])
    cam = (cam_ns-cam_ns[0])/NS
    host = np.array([f["host_rx_ns"] for f in frames])
    st = np.array([s["received_monotonic_ns"] for s in states])
    w0 = frames[0]["camera"]["wall_ns"]
    # 利用每一对同帧时间戳拟合不同走速。拟合残差包括传输抖动，无法估计曝光固定延时。
    x = (host-host[0])/NS
    scale, intercept = np.polyfit(x, cam, 1)
    residual = (cam-(x*scale+intercept))*1000
    ssec = np.interp(st, host, cam)
    origin = datetime.fromisoformat("2026-12-17T"+buttons["alignment"]["estimated_origin_kst"])
    offset = origin.replace(tzinfo=timezone(timedelta(hours=9))).timestamp() - w0/NS
    keytimes = np.array([offset+b["t0"] for b in buttons["presses"]])
    predicted = np.array([ssec[b["sample_index"]] for b in predictions])
    # 推理任务按观测时间定位。没有真实开始/结束的地方不推算模型完成时刻。
    gaps = [{"frame": i, "skipped": row["skipped_before"], "at_s": float(cam[i])}
            for i, row in enumerate(frames) if row["skipped_before"]]
    mis = nearest(st,host)
    prior = np.searchsorted(host, st, side="right") - 1
    causal = (prior >= 0) & (st-host[prior] <= 50_000_000)
    rows = {}
    def describe(name, t, domain):
        rows[name] = dict(count=len(t), start=kst(w0+int(t[0]*NS)), end=kst(w0+int(t[-1]*NS)),
                          interval_ms=stat(np.diff(t)*1000), basis=domain,
                          duplicates=int((np.diff(t)==0).sum()), out_of_order=int((np.diff(t)<0).sum()))
    describe("image",cam,"camera clock")
    describe("state",ssec,"host receive -> camera clock, only for display")
    describe("button",keytimes,"estimated, ~1 s uncertainty")
    describe("inference_observations",predicted,"input time, not prediction completion")
    capture = dict(**LOCK, classification="PARTIAL_DEMO", source=DEMO.name,
        action_status="ACTION_LABEL_UNAVAILABLE", physical_left="upper basket in historic view",
        target_count=0, tx_evidence_count=0, ack_evidence_count=0, missing="no captured target/tx stream",
        manual_success="USER_REPORTED_WITH_LATER_IMAGE", complete_manual_demonstrations=0,
        continuous_attempts=1, autonomous_success_rate="未测试", historical=rows, gaps=gaps,
        mismatches=auditor_indices(st,host,mis), stream_count=len({f["camera"]["stream_id"] for f in frames}),
        discontinuity="recording ended before manual success; later session is separate, not a resumption",
        state_matched_percent=round(100*audit["states_with_image_50ms"]/len(st),3),
        image_near_state_percent=round(100*audit["frames_near_state_50ms"]/len(cam),3),
        prior_images_in_50ms=int(causal.sum()), valid_training_pairs=0, camera_seconds_per_host_second=float(scale),
        camera_minus_host_duration_s=float(cam[-1]-x[-1]), fit_intercept_s=float(intercept),
        abs_fit_residual_ms=stat(abs(residual)), exposure_offset="unknown", phone_start_offset_s=offset,
        phone_capture_end_s=float(cam[-1]-offset), estimated_key_105_128_s=[float(keytimes[104]),float(keytimes[127])],
        later_session=SECOND.name)
    write(OUT/"coverage.json",capture)
    return cam,ssec,keytimes,predicted,capture,w0


def auditor_indices(st,host,mis):
    return np.flatnonzero(abs(st-host[mis])>50_000_000).tolist()


def plot(cam, st, keys, pred, summary, w0):
    font = FontProperties(fname="/mnt/c/Windows/Fonts/msyh.ttc")
    bold = FontProperties(fname="/mnt/c/Windows/Fonts/msyhbd.ttc")
    ink="#14333d"
    secondary="#456170"
    orange="#ac4815"
    fig = plt.figure(figsize=(14,7.8), facecolor="#f7f9f8")
    def label(x,y,t,n=11,color=ink,strong=False,ha="left"):
        fig.text(x,y,t,fontproperties=bold if strong else font, fontsize=n, color=color, ha=ha)
    label(.045,.934,"12 月 17 日示教覆盖  /  红球入左筐",20,strong=True)
    label(.045,.89,"相机停止记录后，手机又记录到 60 次按键。成功段缺少同步画面、反馈和实际目标。",12,secondary)
    label(.958,.933,"PARTIAL_DEMO   ·   0 条可训练",12,orange,True,"right")
    ax=fig.add_axes([.151,.31,.793,.498],facecolor="white")
    ax.set_xlim(-4,790)
    ax.set_ylim(-.65,5.72)
    ax.spines[:].set_visible(False)
    ax.set_yticks(range(6),["预测输入","下发 / 确认","六轴目标","手机按键 ≈","六轴反馈","相机 RGB"],
                  fontproperties=font,fontsize=11)
    for y in range(6):
        ax.axhline(y,color="#dee6e7",linewidth=.7,zorder=0)
    ticks=list(range(0,781,120))+[780]
    ax.set_xticks(ticks,[kst(w0+t*NS)[11:19] for t in ticks],fontsize=10)
    ax.tick_params(length=0,pad=12,colors=secondary)
    ax.axvspan(cam[-1],790,color="#fff1e4",zorder=0)
    ax.axvline(cam[-1],color=orange,ls="--",lw=1.4)
    ax.text(cam[-1]-8,5.85,"13:42:54  停录",ha="right",color=orange,fontproperties=bold,fontsize=10.5)
    ax.text(785,5.85,"仅有录屏，时刻约 ±1 秒",ha="right",color=orange,fontproperties=font,fontsize=10.5)
    for t,y,color,width in [(cam,5,"#096f72",.75),(st,4,"#3578ad",.74),(keys,3,"#a86611",1.3),(pred,0,"#7356b5",2.1)]:
        ax.vlines(t,y-.20,y+.2,color=color,lw=width)
    for t in [cam[i+1] for i,v in enumerate(np.diff(cam)) if v>.14]:
        ax.plot([t],[5.24],marker="v",markersize=3.7,color="#c93e16")
    for y in (1,2):
        ax.text(10,y,"没有可追溯的记录",color="#869398",fontproperties=font,fontsize=10,va="center",backgroundcolor="white")
    for idx,cap,align in [(104,"合爪键", "center"),(127,"张爪键","right")]:
        ax.text(keys[idx],3.32,cap,ha=align,color=orange,fontproperties=bold,fontsize=10)
    for x,caption,val in [(.045,"相机时钟","19.40 Hz"),(.265,"主机收到反馈","0.956 Hz"),(.51,"反馈附近有图像","531 / 532"),(.75,"图像附近有反馈","1,026 / 10,382")]:
        label(x,.195,caption,10.5,secondary)
        label(x,.145,val,17,strong=True)
    label(.045,.083,"横轴为相机实测时间（韩国时间）。三角标记表示图像间隔超过 140 ms。两种配对均用主机接收时间 ±50 ms。",10,secondary)
    label(.045,.045,"反馈经同帧时间桥映射，仅供浏览。预测位置表示输入时刻。按键无法证实夹持、离桌或释放时刻。14:00 的记录另列。",10,secondary)
    fig.savefig(OUT/"coverage.png",dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    plot(*evidence())
