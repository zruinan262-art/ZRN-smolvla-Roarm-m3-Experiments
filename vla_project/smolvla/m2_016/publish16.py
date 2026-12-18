from pathlib import Path
import markdown,hashlib,re
p=Path('reports/report.html')
doc=markdown.markdown(p.with_suffix('.md').read_text(),extensions=['tables','sane_lists'])
p.write_text('<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>M2-016 · 离线验收</title><link rel="stylesheet" href="../theme.css"><style>article{overflow:auto}th,td{white-space:nowrap}h2{margin-top:30px}p{line-height:1.8}</style><main><article class="card"><a href="../index.html">返回交互式三维回放</a>'+doc+'</article></main></html>')
assert doc.count('<table>')>=4
m=Path('manifests/SHA256SUMS')
if str(p) not in m.read_text():
 with m.open('a') as f:f.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p)+chr(10))
for url in re.findall('(?:href|src)="?([^"> ]+)',Path('index.html').read_text()):
 assert Path(url).exists(),url
print('OK',len(doc))
