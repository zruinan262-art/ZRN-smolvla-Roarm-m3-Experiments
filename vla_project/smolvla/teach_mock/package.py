"""生成 F 盘可直接双击的回看页和同一份中文验收报告的 HTML 版。"""
from m2 import *
import sys
from publish import STYLE,JS,MarkdownIt


def atom(name,data):
    dest=inside(OUT/name,OUT)
    if dest.is_file() and dest.read_bytes()==data:
        return
    tmp=dest.with_suffix("."+next_id("new")+".tmp")
    tmp.write_bytes(data)
    os.replace(tmp,dest)


def build():
    payload=read(OUT/"drag-timeline.json")
    n=len(payload["points"])
    check(payload["kind"]==K and payload["episode"]==read(OUT/"drag.json")["episode"] and
          all(x["i"]==i and len(x["q"])==6 for i,x in enumerate(payload["points"])),"OBS_DATA")
    # 唯一可选的目标叠层取自独立对照组，拖动记录自身没有 action。
    table=EP/"mock_writes.jsonl"
    check(sha(table)==read(EP/"mock_integrity.json")[table.name],"REF_CHANGED")
    ref=records(table)
    check(len(ref)==n and all(x["real_tx"] is None and x["seq"]==i and x["kind"]==K and
          x["transport"]=="MEMORY_ONLY" for i,x in enumerate(ref)),"REF_SCOPE")
    payload.update(control=[r["mock_target_rad"] for r in ref],control_source="SEPARATE_MEMORY_ONLY")
    preview=read(OUT/"replay/preview.json")["files"]
    check(all(x["frames"]==n and x["pts_max_error"]<.00051 and (OUT/"replay"/k).stat().st_size==x["bytes"]
              for k,x in preview.items()),"VIDEO_CHANGED")
    html=(SOURCE/"desk.html").read_text()
    html=html.replace("__BUNDLE__",line(payload).replace("<",r"\u003c")).replace("__JAVASCRIPT__",(SOURCE/"desk.js").read_text())
    atom("index.html",html.encode())
    check((LEGACY/"index.html").is_file(),"LEGACY")
    print(OUT/"index.html",len(html))


def report():
    src=SOURCE/"验收报告.md"
    if not src.is_file():
        return
    text=src.read_text()
    if RUN not in text:
        return  # 每个新批次的报告需基于新证据编写，不沿用旧回合结果。
    check(read(OUT/"drag.json")["episode"] in text,"REPORT_RUN_ID")
    atom("验收报告.md",text.encode())
    body=MarkdownIt("commonmark",{"html":False}).enable("table").render(text)
    body=body.replace("<table>",'<div class="scroll"><table>').replace("</table>","</table></div>")
    links='<a href="index.html">← 拖动示教台</a><a href="验收报告.md">Markdown 原文</a>'
    doc='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    doc+='<meta name="referrer" content="no-referrer"><title>002 · 拖动示教验收报告</title><style>'+STYLE+'</style>'
    doc+='<body><header><nav>'+links+'</nav></header><main>'+body+'</main><script>'+JS+'</script></body></html>'
    atom("验收报告.html",doc.encode())


if __name__=="__main__":
    build()
    report()
