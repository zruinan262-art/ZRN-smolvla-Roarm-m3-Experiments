"""沿用 M1 中文静态观测台，显示当前有效应答的线值与单位。"""
import desk08
from experiment import require

def decorate(page):
    page=page.decode("utf8")
    require("M1 · RX06–08" in page and "function feedback(p)" in page,"TEMPLATE")
    page=page.replace("M1 · RX06–08","M1 · RX06-FIX-001")
    page=page.replace('</style>',"""
      .axis.h span:last-child{white-space:nowrap}
      .unitline{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;font-size:12px;color:#39596a;padding:7px 14px}
      #rads,#rtt{font:600 13px Consolas,monospace;color:#0d5462;overflow-wrap:anywhere}
    </style>""",1)
    page=page.replace('<div class="log">','<div class="card unitline"><span>J1–J6 报文 rad　<b id="rads">—</b></span><span>请求至完整响应　<b id="rtt">—</b></span></div><div class="log">',1)
    page=page.replace('function feedback(p){','''function feedback(p){
 $("rads").textContent=p?.wire_rad?.map(v=>v.toFixed(5)).join("　")||"—";
 $("rtt").textContent=p?.latency_ms==null?"—":p.latency_ms.toFixed(2)+" ms";''')
    page=page.replace("停止查询 · ", "查询已停止 · ")
    return page.encode("utf8")

def live():return decorate(desk08.live())

def viewer(*args):
    doc=desk08.replay(*args)
    if b"function feedback(p)" not in doc:return doc
    return decorate(doc)
