from pathlib import Path
import json
def read(p):return Path(p).read_text()
html=read('../M2-008/index.html')
js=read('code/panel.js').replace('/*RESULTS*/',json.dumps(json.loads(read('results.json')),ensure_ascii=False,allow_nan=False))
html=html.replace('M2-008　 /','M2-009　 /').replace('实时训练监控','历史训练曲线').replace('M2-008 · 空载示教','M2-009 · 预测方案').replace('空载人工拖动 · 微调前后对比','空载人工拖动 · 基线与模型对比').replace('href="loss.html"','href="../M2-008/loss.html"').replace('<div class="numbers" id="numbers">',read('code/panel.html')+'<h2>固定样本 · 训练前后对比</h2><div class="numbers" id="numbers">').replace('function update(){',js+'\nfunction update(){').replace("unit=+$('unit').value;","unit=+$('unit').value;bench();")
assert 'function bench()' in html and 'id="overlay"' in html
Path('index.html').write_text(html)
