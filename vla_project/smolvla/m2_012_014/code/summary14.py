from audit import *
u=Path('../M2-014')
a=read(u/'summary.json')
e=read(u/'E.json')
x=a['E']
assert a['best']==1000
lead=f"Step 1000 · E 集 352 窗，MAE {x['0']:.2f}° → {x['1000']:.2f}°，保持姿态 {x['hold']:.2f}°。模拟接近红球，未完成抓放。"
detail=f"""<div class=summary><b>{lead}</b><br>比原始模型降低 {1-x['1000']/x['0']:.1%}。微调模型在 3,520 个预测步中有 143 次大幅跳变和 176 步参考越限，按重叠窗口计。单块 CPU 推理约 1.80 秒。<br>模拟时夹爪角度始终未超过 13.7°，没有形成可信的张开、包围与闭合过程。当前结果不支持实机控制。</div>"""
p=u/'results.js';s=p.read_text().split('put("summary"')[0]
p.write_text(s+'\nput("summary",'+json.dumps(lead,ensure_ascii=False)+');$("report").innerHTML='+json.dumps(detail,ensure_ascii=False)+'+$("report").innerHTML;')
p=u/'report.html';s=p.read_text()
if detail not in s:p.write_text(s.replace('<section class=card>','<section class=card>'+detail,1))
