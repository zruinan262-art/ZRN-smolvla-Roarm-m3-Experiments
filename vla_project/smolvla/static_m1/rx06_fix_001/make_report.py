"""只读中文验收页。时间轴中的每一个点均有真实源图和对应的接收记录。"""
from experiment import *
from html import escape
import json,math
from collections import Counter
from datetime import datetime,timezone,timedelta
OUT=SITE/"analysis-001"
COLORS=["#195c9a","#08765f","#87539b","#996310","#2a778f","#b14734"]
AXES=["底座","肩部","肘部","腕俯仰","腕旋转","夹爪开度"]

def joined(data):
    return ' / '.join(map(str,data))

def series(rows,measure,cy,scale,color,unit):
    previous=None
    drawing=[]
    for i,s in enumerate(rows):
        x=219+9.45*i
        if not s["state"]:
            previous=None
            continue
        v=measure(s)
        y=cy-scale*v
        if previous is not None:
            drawing.append(f'<path stroke="{color}" stroke-width="2" d="M{previous[0]} {previous[1]} L{x} {y}"/>')
        drawing.append(f'<circle cx="{x}" cy="{y}" r="3.3" fill="{color}"><title>时段 {i+1} · 源帧 {s["camera"]["seq"]} · {v:.4f} {unit}</title></circle>')
        previous=(x,y)
    return ''.join(drawing)

def chart(rows):
    p=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="478" viewBox="0 0 1200 478" role="img" aria-label="六轴有效采样点与主机时差，灰带为未发送时段">',
       '<rect width="1200" height="478" rx="8" fill="#fff"/>',
       '<g font-family="Segoe UI,Microsoft YaHei,sans-serif" fill="#243e55" font-size="15">',
       '<text x="18" y="26" font-weight="700">关节角度与采样分布</text>',
       '<text x="217" y="26" fill="#526477">圆点对应实际观测，灰带为未发送的时段。仅连接相邻有效点。</text>']
    for k,s in enumerate(rows):
        if not s['state']:
            p.append(f'<rect x="{219+9.45*k-4.725:.2f}" y="44" width="9.45" height="378" fill="#e9eef2"/>')
    for k in range(11):
        x=214.275+94.5*k
        p.append(f'<path d="M{x} 44 V422" stroke="#d4dedf"/><text x="{x}" y="451" text-anchor="middle">{k} s</text>')
    for j in range(6):
        y=68+48*j
        z=[s['state']['q_deg'][j] for s in rows if s['state']]
        base=(max(z)+min(z))/2
        gain=32/max(.1,max(z)-min(z))
        p.append(f'<text x="18" y="{y+5}" font-weight="600" fill="{COLORS[j]}">J{j+1} {AXES[j]}</text><text x="195" y="{y+5}" text-anchor="end">{base:.4f}°</text>')
        p.append(f'<path d="M214 {y} h945" stroke="#d2dce0" stroke-dasharray="2 5"/>')
        p.append(series(rows,lambda s:s["state"]["q_deg"][j],y+base*gain,gain,COLORS[j],"°"))
    p.append('<text x="18" y="377" font-weight="600">主机到达差</text><text text-anchor="end" x="195" y="348">50 ms</text><text text-anchor="end" x="195" y="416">0 ms</text>')
    for n in [0,10,25,50]:
        p.append(f'<path d="M214 {410-1.36*n} h945" stroke="#b2cbca" stroke-dasharray="3 6"/>')
    p.append(series(rows,lambda s:s["host_gap_ms"],410,1.36,"#078575","ms"))
    p.append('</g></svg>')
    return ''.join(p)

def build():
    stats=read(OUT/"stats.json")
    ver=read(OUT/"independent.json")
    log=read(DATA/"receiver.json")
    rows=[json.loads(q) for q in (OUT/"sync.jsonl").read_bytes().splitlines()]
    sim=read(CHECK/"schedule-sim.json")["variants"]
    r=stats["rx06"]
    p=r["decoded"]
    assert stats["id"]==ID and ver["valid"]==54 and ver["skip_counts"]=={"BELOW_95MS":38,"OVER_15MS":9}
    assert stats["rx06_pass"] and not stats["rx07_target_passed"] and not stats["rx08_full_10hz_passed"]
    assert len(rows)==100 and stats['pairs']=={"10":14,"25":45,"50":53}
    stamp=datetime.fromtimestamp(r["tx_utc_ns"]/1e9,tz=timezone(timedelta(hours=9))).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    svg=chart(rows)
    create(OUT/"joints.svg",svg.encode())
    trows=[]
    for i,name in enumerate(AXES):
        load=stats["load_stats"][i]
        trows.append(f'<tr><th style="color:{COLORS[i]}">J{i+1} {name}</th><td>{p["wire_rad"][i]:.9f}</td><td>{p["wire_deg"][i]:.5f}°</td><td>{p["q"][i]:.9f}</td><td>{p["q_deg"][i]:.5f}°</td><td>{int(load["min"])} … {int(load["max"])}</td><td>开 · 1</td><td>{stats["joint_variation"][i]["span_deg"]:.4f}°</td></tr>')
    pairrows=[]
    for limit in ("10","25","50"):
        n=stats["pairs"][limit]
        pairrows.append(f'<tr><th>≤ {limit} ms</th><td>{n}</td><td>{n}%</td><td>{100*n/53:.2f}%</td></tr>')
    timing=[]
    for label,name in (("请求至完整应答","latency_ms"),("发送间隔","tx_intervals_ms"),("接收间隔","rx_intervals_ms"),("接收间隔与 100 ms 的绝对差","abs_jitter_ms"),("采样图像间隔","camera_interval_ms"),("图像与完整应答到达差","gap_ms")):
        d=stats[name]
        timing.append('<tr><th>'+label+'</th>'+''.join(f'<td>{d[k]:.3f}</td>' for k in ("min","mean","p50","p95","max","std"))+'</tr>')
    first=escape((DATA/'T1051.jsonl').read_bytes().splitlines()[0].decode())
    duration=stats["duration_ms"]/1000
    page=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>RX06-FIX-001 ／ 静态联合验收</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#eff4f5;color:#15334b;font:15px/1.65 "Segoe UI","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}}
main,header>div{{width:min(1180px,94%);margin:auto}}header{{background:#0e2d41;color:#fff;padding:35px 0 31px;border-top:5px solid #52d6b3}}
header small{{letter-spacing:1px;color:#91e2cc;overflow-wrap:anywhere}}h1{{margin:8px 0;font-size:clamp(23px,3.2vw,38px);letter-spacing:.3px}}header p{{color:#d5e5eb;margin:0}}h2{{font-size:20px;margin:0 0 12px}}h3{{font-size:16px;margin:20px 0 8px}}
nav{{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}}a{{color:#006b68;text-underline-offset:4px}}nav a{{text-decoration:none;padding:8px 15px;border:1px solid #577489;color:#fff;border-radius:6px}}nav a:first-child{{background:#8de3cb;border-color:#8de3cb;color:#073341;font-weight:700}}a:hover{{text-decoration:underline}}
section,.card{{background:white;border:1px solid #d7e2e6;border-radius:12px;padding:22px 24px;margin:16px 0;box-shadow:0 2px 5px #13364e08;min-width:0}}.grid{{display:grid;gap:14px;grid-template-columns:repeat(3,1fr);margin:19px 0 16px}}.card{{margin:0;border-top:4px solid #c37a28;padding:18px 20px}}.ok{{border-top-color:#138169}}.card b{{display:block;font-size:26px;margin:7px 0}}.card span{{font-size:14px;color:#455e6e}}.tag{{color:#956022;font-weight:700}}.ok .tag{{color:#117259}}.note{{color:#4c6575;font-size:14px}}.callout{{padding:12px 16px;background:#fff5df;color:#774308;border-radius:7px}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}}td,th{{padding:9px 12px;border-bottom:1px solid #e0e9ec;text-align:right}}th:first-child{{text-align:left}}thead{{background:#edf4f5}}tr:last-child td,tr:last-child th{{border:0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3f6;padding:15px;border-radius:7px;color:#243e55}}summary{{cursor:pointer;color:#006b68;font-weight:600}}img{{width:100%;height:auto;display:block}}figure{{margin:0;min-width:0}}figcaption{{padding:6px 0;font-size:13px;color:#4e6a78}}.photos{{display:grid;grid-template-columns:1.413fr 1fr;gap:13px}}.photos img{{border-radius:8px}}.plot{{min-width:900px}}footer{{padding:8px 0 34px;color:#516d7e}}p:last-child{{margin-bottom:0}}
@media(max-width:780px){{.grid,.photos{{grid-template-columns:1fr}}section,.card{{padding:15px}}.card b{{font-size:23px}}}}
@media print{{section,.card{{break-inside:avoid;box-shadow:none}}header{{color:#0e2d41;background:white}}header p,header small{{color:#0e2d41}}nav{{display:none}}.plot{{min-width:0}}}}
</style></head><body>
<header><div><small>{ID}</small><h1>单次查询通过，连续采集未达到 10 Hz</h1>
<p>{stamp} KST　·　RoArm-M3-S　·　COM4 已关闭　·　仅静态观测</p>
<nav><a href="review.html">打开 100 帧同步回放　→</a><a href="#timing">通信与配对</a><a href="#diagnosis">故障分析</a><a href="#data">下载数据</a></nav></div></header>
<main><div class="grid">
<div class="card ok"><div class="tag">RX06　通过</div><b>{r["rx_length"]} B　／　{r["latency_ms"]:.3f} ms</b><span>完整 T1051，含 CRLF。电压 {p["volts"]:.2f} V，六轴扭矩开关均为 1。</span></div>
<div class="card"><div class="tag">RX07　频率未达标</div><b>{stats["rx_hz"]:.3f} Hz</b><span>连续 {duration:.0f} 秒，发送 53 次，收到 53 包。另有 47 个计划时段未发送。</span></div>
<div class="card"><div class="tag">RX08　部分通过</div><b>53 / 100 组</b><span>100 张采样图像。53 组主机到达差 ≤50 ms，物理同步未知。</span></div></div>
<section><h2>同一时段的原图与正式 ROI</h2>
<div class="photos"><figure><img src="images/0000.jpg" alt="首个有效时段的相机原图"><figcaption>CAM-001　·　1920 × 1080 MJPG　·　源帧 #{rows[0]["camera"]["seq"]}</figcaption></figure>
<figure><img src="roi/0000.jpg" alt="同一帧的正式裁剪区域"><figcaption>ROI (560, 4, 1328, 1055)　·　到达差 {rows[0]["host_gap_ms"]:.3f} ms</figcaption></figure></div>
<p>299 张原始 JPEG 经逐张解码，序号连续，摘要各异。原始帧率 {stats["source_hz"]:.3f} FPS，选帧频率 {stats["sample_hz"]:.3f} FPS，正式 ROI 平均亮度 {ver["source_luma"]["mean"]:.2f} / 255。100 张选帧与源文件逐字节一致，已独立重做全部裁剪并核验。</p></section>
<section><h2>六轴读数与负载</h2><div class="scroll"><table><thead><tr><th>关节</th><th>报文 rad</th><th>报文角度</th><th>界面 rad</th><th>界面角度</th><th>原始负载范围</th><th>扭矩开关</th><th>角度极差</th></tr></thead><tbody>{''.join(trows)}</tbody></table></div>
<p class="note">J6 的显示开度为 π − g。J2 负载为示例固件中两台舵机负载之差。负载不是电流。全部 54 包的六轴角度与负载相同，电压在 {stats["volts"]["min"]:.2f}–{stats["volts"]["max"]:.2f} V 之间。静态相同读数无法证明每个舵机都刷新了数据。温度、电流及逐轴成功标志均未知。</p>
<div class="scroll"><img class="plot" alt="真实时间序列，六轴角度在各有效时段读数相同，空缺未补齐" src="joints.svg"></div>
<p>控制板末端 XYZ 为 <b>{joined(f"{x:.3f}" for x in p["xyz_mm"])} mm</b>，俯仰 {p["tilt"]:.6f} rad。本地官方示例以肩部为高度参考，按报文角度复算与板端一致。回放中的 URDF 末端使用世界坐标 ({joined(f"{x:.3f}" for x in ver["urdf_world_mm"])}) mm，扣除肩关节高度 123.059 mm 后仍相差 {ver["residual_mm"]:.3f} mm。两者分开展示，未做实机标定。</p>
<details><summary>查看 RX06 原始 JSON</summary><pre>{first}</pre></details></section>
<section id="timing"><h2>通信与配对</h2><div class="scroll"><table><thead><tr><th>指标 · ms</th><th>最小</th><th>均值</th><th>P50</th><th>P95</th><th>最大</th><th>标准差</th></tr></thead>
<tbody>{''.join(timing)}</tbody></table></div>
<p>RX07 已发请求的丢包率 0%，计划时段缺失率 47%。有效首尾间隔计算为 {stats["rx_hz"]:.5f} Hz，按完整 10 秒计为 5.30 包/秒。单次 RX06 未计入连续统计。</p>
<div class="scroll"><table><thead><tr><th>主机窗口</th><th>有效配对数</th><th>占 100 个计划时段</th><th>占 53 个有效状态</th></tr></thead><tbody>{''.join(pairrows)}</tbody></table></div>
<p class="note">统一 Windows 单调时钟。每个 100 ms 时段选择完整应答到达后首张符合条件的图像，最多等待 50 ms。缺状态时只选靠近时段中心的图像。另有 {stats["camera_off_grid"]} 张选帧偏离时段中心超过 15 ms，配对且中心偏差 ≤15 ms 的有 {ver["on_grid_pairs"]} 组。没有使用插值或重复帧。传感器曝光和逐个关节的采样时间不可见。</p></section>
<section id="diagnosis"><h2>故障分析与下一步</h2>
<h3>历史 CE_OVERRUN 未复现</h3>
<p>本轮串口独占开闭各 1 次，驱动为 CP210x 11.5.0.417。独立接收线程持续读取，原始字节先入内存，完整性检查、可视化和图像导出分开处理。主机请求 65,536 B 接收队列，驱动前后均报告 640 B。收发计数 17,496 / 540 B，所有 54 个报文长度均为 324 B。驱动越限、溢出、帧及奇偶错误均为 0。历史故障的触发因素仍待隔离。</p>
<h3>10 Hz 调度缺口</h3>
<p>38 次检查距上次实际发送不足 95 ms，9 次已晚于目标超过 15 ms。每次跳过前，上一次完整应答均已至少提前 {ver["min_prior_response_lead_ms"]:.3f} ms 返回。未追赶发送，未重发。</p>
<p>仅离线测试的候选修正会在下一次发送临近时避免发起长阻塞读，并等到最小间隔满足后再作判断。模拟读阻塞与并行图像负载下，基线 {sim[0]["burst_valid"]}/100，候选 {sim[1]["burst_valid"]}/100。模拟结果不计入实机验收。</p>
<p class="callout">暂停在 M1-C 串口关闭后。进入 M2 的数据采集条件仍不满足。复验需要新的单次开口授权和当时的现场安全确认。没有执行任何运动、扭矩控制、示教、轨迹重放或训练。</p></section>
<section id="data"><h2>数据与核验</h2><p>
<a href="joints.csv">六轴 CSV</a>　·　<a href="sync.jsonl">同步 JSONL</a>　·　<a href="joints.svg">六轴曲线</a>　·　<a href="stats.json">性能统计</a>　·　<a href="independent.json">独立核验</a>　·　<a href="../one-connection/data/T1051.jsonl">原始应答</a>　·　<a href="../one-connection/data/receiver.json">串口凭据</a>　·　<a href="../SHA256SUMS">SHA256 清单</a></p>
<p class="note">REAL_STATIC_OBSERVATION　·　动作标签 0　·　禁止用于训练　·　图像回放仅在本机运行，无机械臂控制通道。</p></section>
<footer>RX06-FIX-001　/　M1-C　/　2026-12-18 KST</footer></main></body></html>'''
    create(OUT/"report.html",page.encode("utf8"))

if __name__=="__main__":build()
