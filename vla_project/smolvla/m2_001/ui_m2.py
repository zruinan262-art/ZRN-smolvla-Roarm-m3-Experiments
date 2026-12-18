"""在原中文界面中复用同步画面、六轴曲线和三维投影。"""
from record_m2 import HERE,e,livefix,MODEL
import desk08

def review(stats,rows,path):
    # 回看文件仅包含 JPEG 与历史关节状态；不调用设备端。
    gaps=[r["host_gap_ms"] for r in rows if r["host_gap_ms"] is not None]
    meta=dict(stats,kind=e.REAL,rx_hz=stats["hz"],frames=sum(bool(r["camera"]) for r in rows),
              queries=stats["states"],pairs={str(n):sum(v<=n for v in gaps) for n in (10,25,50)})
    page=livefix.viewer(meta,rows,path,MODEL).decode()
    label="M1 静态档案检查" if stats["kind"]=="M1_ARCHIVE_CHECK" else "M2 空载示教 · 离线回看"
    for old,new in (("M1 · RX06-FIX-001",label),("六轴静态观测与视觉同步","三维轨迹与图像同步回看"),
        ("CAM-001 · 单次状态查询通过后联合采样 10 秒 · 10 Hz","只读记录 · 5 Hz · 没有机械臂控制接口"),
        ("静态观测。","观测记录。"),("静态观察","离线查看"),("100 个计划时段","25 个计划时段"),
        (" / 101"," / 25"),(" / 100"," / 25"),("repeat(100,","repeat(25,"),('max="99"','max="24"'),
        ("0,99)","0,24)"),("i<100;","i<25;"),("===99","===24"),(">=99",">=24"),("},100);","},200);"),
        ("*100/ticks","*25/ticks"),("d.gap/50","d.gap/100"),("OUTSIDE_50MS","OUTSIDE_100MS"),
        ('trace.counts[2]+" / 0"',str(len(gaps))+'+" / 0"'),("状态查询 / 上限","反馈 / 计划"),
        ("三维姿态","三维运动轨迹")):
        page=page.replace(old,new)
    if stats.get("id") in ("M2-006","M2-010","M2-010.1","M2-011"):
        n=len(rows)
        page=page.replace("const noData={",'const noData={DEADLINE:"调度跳过",')
        for a,b in (("25 个计划时段",f"{n} 个计划时段"),(" / 25 帧",f" / {n} 帧"),(' / 25"',f' / {n}"'),(" / 25  ",f" / {n}  "),
                    ("repeat(25,",f"repeat({n},"),('max="24"',f'max="{n-1}"'),("0,24)",f"0,{n-1})"),("i<25;",f"i<{n};"),
                    ("===24",f"==={n-1}"),(">=24",f">={n-1}"),("*25/ticks",f"*{n}/ticks")):
            page=page.replace(a,b)
        if stats["kind"]==e.SYN:page=page.replace("实测记录","模拟测试")
    if "task" in stats:
        from html import escape
        t=stats["task"]
        q=stats["quality"]
        info=" · ".join(f"{k} {v['pairs']} 对" for k,v in q["coverage"].items())
        if t.get("mode")=="HUMAN_ASSISTED":
            info=f"HUMAN_ASSISTED · 仅供审核 · 辅助事件 {len(t['assistance'])} 条 · "+info
        if stats["id"]=="M2-011":
            info=f"{t['take']} · HUMAN_ASSISTED · 待审核 · {q['actions']} 个推导标签 · {q['windows10']} 个十步窗口"
        if t.get("layout"):info=f"布局 {t['layout']} · {t['order']} · TASK-{t['code']} · "+info
        banner=f"""<section style="padding:12px;background:#e3f2ef;color:#134d48">
        {escape(t['language'])} · 初始位置 {escape(t['initial'] or '未登记')} · 目标{"右篮" if t["target"]=="right basket" else "左篮"}<br>
        {info}<br>有效配对 {q['paired']}/{q['planned']} · 缺失 {len(q['missing'])} · 满足时间要求的十步窗 {q['timing_windows_10']}
        · 人工结果见 outcome.json，缺省为未确认</section>"""
        page=page.replace("M2 空载示教","M2-011 抓放" if stats["id"]=="M2-011" else "M2 红球抓放").replace("<body>","<body>"+banner,1)
    return page.encode()

def page():
    html=livefix.decorate(desk08.base().encode()).decode()
    a=html.index('<div class="tools"><button class="primary"')
    b=html.index('</div></div>',a)
    html=html[:a]+'''<div class="tools">
<button id="start" class="primary" disabled>开始记录</button><button id="stop" class="stop" disabled>停止记录</button>
<button id="save" disabled>保存本次示教</button><button id="discard" disabled>放弃本次示教</button>'''+html[b:]
    html=html.replace('</header>','''</header>
<section class="inner" id="session"><b id="gate">等待现场确认及独立授权</b>
<span id="tip">当前仅预览 · 请勿卸力或拖动</span><span class="grow"></span>
<button id="trajectory" disabled>查看三维轨迹</button><button id="review" disabled>图像与关节同步回看</button></section>''')
    html=html.replace('</style>','''#session{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:10px 12px;background:#fff6df;color:#724506;border-radius:9px;margin-top:12px}
#session button{font-size:13px}.lead{flex-wrap:wrap;gap:10px}button:disabled{cursor:not-allowed;opacity:.55}#tip{font-size:13px}</style>''')
    for old,new in (("M1 · RX06-FIX-001","M2-001"),("本机只读","仅记录 · 无控制"),("六轴静态观测与视觉同步","空载人工拖动示教"),
        ("CAM-001 · 单次状态查询通过后联合采样 10 秒 · 10 Hz","CAM-001 · 5 Hz · 最长 5 秒 · 主机配对 ≤100 ms"),
        ("关闭相机预览","退出示教台"),("静态观察","仅观察"),("状态查询 / 上限","六轴反馈 / 计划"),
        ("短测采集 · 10 Hz × 10 秒","记录进度"),(" / 100 帧"," / 25 组"),(" / 101"," / 25"),
        ("退出预览按 Q 或 Esc　·　时间取自 Windows 读帧返回","记录与扭矩独立 · 不生成动作标签"),
        ("只请求状态。开口可能引起复位和初始化运动。关闭软件无法机械制动。","本页不能卸力、运动或执行轨迹。停止记录不会恢复扭矩，也不能替代物理急停。"),
        ('data.count+"%"','data.count*4+"%"'),(':"身份未核实"',':"未打开"'),
        ('TEST:"相机短测中"','TEST:"实时预览"'),('95-(performance.now()', '85-(performance.now()')):
        html=html.replace(old,new)
    return (html.split("async function closeCamera()")[0]+(HERE/"panel.js").read_text(encoding="utf8")+"</script></body></html>").encode()
