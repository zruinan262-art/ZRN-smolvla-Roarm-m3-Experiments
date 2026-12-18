from pathlib import Path
js=Path('/home/robotuser/roarm_ws/vla_project/smolvla/offline_prep/viewer.js').read_text()
plot=js[js.index("const SVG="):js.index('function moveMarker')].replace("+' s'","+unit").replace('hatch=null)','hatch=null,unit=" s")')
Path('plots/chart.js').write_text(plot)
Path('loss.html').write_text("""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>M2-013 · 训练监控</title>
<style>body{font-family:"Microsoft Yahei",sans-serif;max-width:1040px;margin:6vh auto;padding:20px;color:#162f47;background:#f4f7fa}section{padding:24px;background:white;border-radius:18px;margin:18px 0}svg text{font-size:11px;fill:#53667c}b{color:#007569}a{color:#12678d}small{letter-spacing:2px}#k{font-size:18px}svg{display:block;width:100%}</style>
<small>M2-013　/　DERIVED_ACTION　/　CPU</small><h1>动作专家微调监控</h1><div id="k">等待读取首步记录…</div>
<section><b>训练 Loss</b>　灰蓝为单步值，绿色为最近 5 步均值<div id="loss"></div></section>
<section><b>梯度范数</b>　裁剪前<div id="grad"></div></section>
<section><b>固定 D 验证 Loss · 每 50 步</b><div id="vl"></div></section><a href="../M2-012/index.html">数据审核</a>　<a href="../M2-014/index.html">三维离线演示</a><p>横轴为优化步。每步的样本和噪声可能不同，Loss 不直接代表固定输入下的关节误差。</p>
<script src="plots/chart.js"></script><script>
const $=i=>document.getElementById(i),fmt=(n,p)=>n.toFixed(p),put=(i,t)=>$(i).textContent=t;
let data;
function update(d){data=d;const a=d.rows,s=a.at(-1);if(!s)return;
put("k",(d.done?"已结束":"训练中")+"　Step "+s.step+" · "+(s.step/10).toFixed(1)+"%　预计还需 "+Math.ceil(s.elapsed/s.step*(1000-s.step)/60)+" 分钟　CPU "+s.cpu_percent.toFixed(1)+"%　梯度 "+s.grad_norm.toFixed(3)+"　验证 Loss ("+s.validation_step+") "+s.validation_loss.toFixed(4)+"　Loss "+fmt(s.loss,5)+"　学习率 "+s.lr.toExponential(2)+"　"+fmt(s.seconds,2)+" 秒/步　·　峰值驻留内存 "+fmt(s.peak_rss_mib/1024,2)+" GiB");
const x=a.map(v=>v.step),y=a.map(v=>v.loss),ma=y.map((_,i)=>y.slice(Math.max(0,i-4),i+1).reduce((p,q)=>p+q)/Math.min(5,i+1));
plot("loss",[{x,y,color:"#98aec3",thin:true},{x,y:ma,color:"#008778"}],s.step,null,false,null,"");
plot("vl",[{x,y:a.map(v=>v.validation_loss),color:"#0760af"}],s.step,null,false,null,"");plot("grad",[{x,y:a.map(v=>v.grad_norm),color:"#bb581e"}],s.step,null,false,null,"")}
function tick(){const s=document.createElement("script");s.src="./live.js?"+Date.now();s.onload=s.onerror=()=>{s.remove();if(!data?.done)setTimeout(tick,2000)};document.body.append(s)}
window.onresize=()=>{if(data)update(data)};tick()
</script></html>""")
