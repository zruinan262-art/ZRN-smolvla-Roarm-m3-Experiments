"""将同一份本地 Markdown 交付为可双击运行的中文 HTML，便于 Windows 查看与复制命令。"""
from pathlib import Path
import html
import os
import uuid
from markdown_it import MarkdownIt

from common import OUT,inside

STYLE="""
:root{--text:#17363e;--muted:#557174;--brand:#076d61;--line:#d6e3e0;--bg:#f2f6f5}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.8 "Segoe UI","Microsoft YaHei",sans-serif;overflow-wrap:anywhere}
header{background:#0d3037;color:white}nav,main{max-width:1080px;margin:auto}nav{display:flex;align-items:center;gap:22px;padding:18px 25px;flex-wrap:wrap}nav a{color:#d2efe6;text-decoration:none;font-size:14px}nav a[aria-current]{color:white;font-weight:700;text-decoration:underline;text-underline-offset:6px}
main{padding:28px 42px 52px;margin:22px auto 50px;background:white;border:1px solid var(--line);border-radius:15px}
h1,h2,h3{line-height:1.46}h1{font-size:28px;margin:5px 0 18px}h2{font-size:22px;margin-top:34px;padding-top:20px;border-top:1px solid var(--line)}h3{font-size:18px;margin-top:22px}
strong{font-weight:650}a{color:var(--brand);text-decoration-color:#92bdad;text-underline-offset:4px}a:hover{text-decoration-thickness:2px}
p,ul,ol{margin:.9em 0}li{margin:.36em 0}pre,code{font:14px/1.7 ui-monospace,Consolas,monospace;tab-size:2}
code{background:#edf5f3;color:#14483f;padding:1px 4px;border-radius:4px}
pre{color:#14353e;background:#eff6f5;white-space:pre-wrap;margin:.6em 0;padding:15px;border-radius:9px;border:1px solid var(--line);overflow-wrap:anywhere}
pre code{padding:0;background:none}button{display:block;margin-left:auto;padding:7px 15px;font:14px inherit;color:#075948;border:1px solid #9dbfb7;background:white;border-radius:7px;cursor:pointer}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:10px 12px;border:1px solid var(--line);text-align:left;vertical-align:top;min-width:90px}th{background:#eaf2ef;color:#22594e;white-space:nowrap}td:first-child{font-weight:600}td code{font-size:13px}
img{display:block;width:100%;height:auto}blockquote{margin:0;padding:5px 22px;background:#fff2df;color:#793e11;border-left:4px solid #ce8236;border-radius:6px}
@media(max-width:700px){main{padding:20px 15px;margin:8px;border-radius:12px}nav{gap:10px;padding:14px 16px}h1{font-size:23px}h2{font-size:20px}body{font-size:15px}ol,ul{padding-left:22px}td,th{min-width:95px}}
@media print{body,main{background:white;margin:0;padding:0;border:none}nav,button{display:none}h1,h2,h3{break-after:avoid}tr,pre{break-inside:avoid}}
"""
JS="""
document.querySelectorAll('pre').forEach(p=>{
 const b=document.createElement('button');b.textContent='复制本段';
 b.onclick=async()=>{
  try{await navigator.clipboard.writeText(p.textContent.trimEnd());b.textContent='已复制'}
  catch(e){const s=window.getSelection();const r=document.createRange();r.selectNodeContents(p);s.removeAllRanges();s.addRange(r);b.textContent='已选中，请按 Ctrl+C'}
 };
 p.before(b)
});
"""
DOCS=["验收报告","操作卡","采集协议","运行说明"]


def publish():
    md=MarkdownIt("commonmark",{"html":False}).enable("table")
    for name in DOCS:
        path=inside(OUT/(name+".md"),OUT)
        body=md.render(path.read_text(encoding="utf-8")).replace("<table>",'<div class="scroll"><table>').replace(
            "</table>","</table></div>")
        links='<a href="index.html">← 查看页</a>'
        for item in DOCS:
            links+=f'<a href="{item}.html"'+(' aria-current="page"' if item==name else '')+'>'+item+'</a>'
        links+='<a href="'+name+'.md">Markdown 原文</a>'
        doc='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        doc+='<meta name="referrer" content="no-referrer"><title>M3S · '+name+'</title><style>'+STYLE+'</style></head>'
        doc+='<body><header><nav>'+links+'</nav></header><main>'+body+'</main><script>'+JS+'</script></body></html>'
        tmp=path.with_suffix("."+uuid.uuid4().hex[:8]+".tmp")
        tmp.write_text(doc,encoding="utf-8")
        os.replace(tmp,path.with_suffix(".html"))
        print(path.with_suffix(".html"))


if __name__=="__main__":
    publish()
