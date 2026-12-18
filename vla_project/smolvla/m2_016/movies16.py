from geometry16 import *
from PIL import Image,ImageDraw,ImageFont
from movie14 import face
import subprocess
V=Path('video');P=Path('predictions')
names=['','第一轮与第二轮训练曲线','真实示教与第二轮预测对比','第一轮与第二轮抓取对比','第二轮红球左框自主抓取','六任务自主抓取合集','语言指令变化轨迹对比']
colors=['#c45b26','#008779','#3964bd','#9f438a']
def label(x,y,msg,n=21,color='#19374d'):d.text((x,y),str(msg),font=face(n),fill=color)
def head(title,lang):
 d.rectangle((0,0,1280,97),fill='#102e41');label(32,9,title,29,'white');label(34,53,lang,22,'#8fdfd4')
def movie(k,ids,draw,fps=5):
 global d,im
 f=V/('%02d_'%k+names[k]+'.mp4')
 if f.exists():return
 print(f)
 tmp=V/f'temp{k}.mp4'
 p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(fps),'-i','-','-vf','fps=30','-c:v','libx264','-preset','veryfast','-threads','3','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE)
 try:
  for j,i in enumerate(ids):
   im=Image.new('RGB',(1280,720),'#f2f6f8');d=ImageDraw.Draw(im)
   draw(i);d.rectangle((0,713,(j+1)*1280/len(ids),720),fill='#09867e')
   if j==len(ids)//2:im.save(V/f'{k}.jpg',quality=92)
   p.stdin.write(im.tobytes())
 finally:p.stdin.close()
 assert p.wait()==0;tmp.replace(f)
@lru_cache(None)
def loadsim(n):return dict(np.load(S/(n+'.npz'))),read(S/(n+'-stats.json'))
def mesh(x,y,size,q,pos,tr,j):
 a=frame(view,q,pos,len(tr));col=[(27,91,202),(118,137,0),(189,100,57)][j]
 cv2.polylines(a,[view.project(tr)],False,col,4,cv2.LINE_AA)
 cv2.circle(a,tuple(view.project(tr[-1])),6,col,-1,cv2.LINE_AA)
 im.paste(Image.fromarray(a[:,:,::-1]).resize((size,size),Image.LANCZOS),(x,y))
def result(v):
 if v['placed']:return '进入目标框并释放'
 if v['grasp'] is not None:return '夹持后未完成放置'
 if v['contact'][1]:return '发生接触，未稳定夹持'
 return '无目标接触' if v['name'].startswith('bullet') else '球体静止，未模拟接触'
def pair(i):
 head(f'M2-016    /    同条件运动学闭环    ·    每次执行前两步    ·    {i/5:.1f} 秒',langs[0]+'     /     仅作轨迹对照，未模拟接触')
 for j,n in enumerate(['first','reference01']):
  a,v=loadsim(n);x=25+j*630;mesh(x,164,475,a['q'][i],a['pos'][i],a['tcp'][:i+1],j)
  label(x,112,['第一轮  1000  ·  H10',f'第二轮  {best}  ·  H5'][j],24,colors[j])
  for k,s in enumerate(['距球心',f"{a['dist'][i]:.1f} mm",'J6 开度',f"{np.degrees(a['q'][i,5]):.1f}°",'最近',f"{v['minimum']:.1f} mm",'穿球帧',v['sphere'][1],'穿桌帧',v['table'][1]]):label(x+488,171+44*k,s,19,colors[j] if k%2 else '#526573')
  label(x,653,result(v),20)
def solo(arg):
 j,i=arg;n='bullet%02d'%(j+1);a,v=loadsim(n)
 head(f'M2-016    /    Bullet 动力学闭环    ·    第二轮 {best}    /    TASK 0{j+1}     ·    {i/5:.1f} 秒',langs[j])
 mesh(22,116,570,a['q'][i],a['pos'][i],a['tcp'][:i+1],1)
 label(630,118,result(v),27,colors[0]);label(630,169,f"目标距离   {a['dist'][i]:.1f} mm    /    全程最近   {v['minimum']:.1f} mm")
 label(630,211,f"J6   {np.degrees(a['q'][i,5]):.1f}°      指尖间距估计   {a['span'][i]:.1f} mm")
 im.paste(Image.open(S/n/f'{min(75,i//5):03}.png'),(631,271))
 label(631,532,'最近一次模型输入',17)
 for k,s in enumerate(['接触帧   '+str(v['contact'][1]),'双指同时接触帧   '+str(v['bilateral'][1]),'限动帧（桌 / 框 / 自碰）','  /  '.join(map(str,v['blocked'])),'全程最接近   '+v['nearest_color']+'球']):label(925,274+48*k,s,19)
 label(631,597,'物体位置、质量和摩擦为假设，关节按预测限速执行。',19)
 label(631,642,'独立仿真   /   无真实未来状态   /   无吸附',20,colors[1])
def teach(k):
 i,h=divmod(k,5);s=ids[i];q=panel['q'][s];y=panel['best'][s];a=panel['target'][s];slot=rows[panel['ids'][s]]['slot']
 head(f'M2-016   /   EP-000038   ·   E 历史复评   /   输入时隙 {slot}   ·   预测 +{(h+1)*.2:.1f} 秒',langs[0]+'    /    每个窗口重新使用真实输入')
 for j,qs in enumerate([a,y]):
  x=26+628*j;tr=[c.tcp(u) for u in [q,*qs[:h+1]]]
  mesh(x,159,499,qs[h],balls,tr,j);label(x,112,['人工辅助反馈',f'第二轮 {best} 预测'][j],24,colors[j])
  label(x,667,f"J6  {np.degrees(qs[h,5]):.1f}°    /    静态参考球距  {np.linalg.norm(tr[-1]-balls[0])*1000:.1f} mm",19)
  im.paste(Image.open(R/'EP-000038'/rows[panel['ids'][s]]['image']).resize((160,90)),(x+435,159))
def curve(i):
 head('M2-016   /   动作专家训练    ·    CPU   /   Batch 1','第一轮 H10   ·   第二轮 H5    /    横轴为各轮进度，曲线为 40 步滑动平均')
 for j,r in enumerate(history):
  x=40+j*623;y=np.array([v['loss'] for v in r]);v=np.convolve(y,np.ones(40)/40,'valid')
  top=max(.25,v.max()*1.05);pts=[(x+k*555/len(v),580-m*340/top) for k,m in enumerate(v[:int(len(v)*i/100)])]
  label(x,148,['第一轮','第二轮'][j]+f'   {len(pts)+39} 步     Loss {v[len(pts)-1]:.4f}',24,colors[j])
  for m in range(5):
   z=580-85*m;d.line((x,z,x+560,z),fill='#ccd9df');label(x,z-26,f'{top*m/4:.3f}',16)
  if len(pts)>1:d.line(pts,width=4,fill=colors[j])
  label(x,608,'0');label(x+473,608,str(len(r))+' 步')
 label(40,664,'两轮动作块长度与采样分布不同。泛化对比使用相同的历史 E 窗口。',19)
def language(i):
 key=['approach','carry'][i//45];seed=i%45//15;k=i%15//3
 head('M2-016   /   同图同状态，切换指令     ·    '+('接近' if key=='approach' else '搬运')+f'   /   seed {7014+seed}    +{(k+1)*.2:.1f} 秒','Red / Green / Blue   ·   left (L) / right (R)    ·    TCP 相对位移 mm    /    横轴 Y，纵轴 X')
 for j,n in enumerate(['first','best']):
  r=langdata[n][key];x=328+j*620
  label(x-265,128,['第一轮 1000',f'第二轮 {best}'][j]+f"   指令波动 {r['lang_sd_mm']:.2f}   种子波动 {r['seed_sd_mm']:.2f}",20)
  for b in [-100,-50,0,50,100]:
   d.line((x-235,412+b*2,x+235,412+b*2),fill='#cad5df');label(x-265,401+b*2,-b,14)
   d.line((x+b*2,180,x+b*2,638),fill='#cad5df');label(x+b*2,638,b,14)
  for t,y in enumerate(r['paths'][seed]):
   u=np.array(y[:k+1])-r['origin'];pts=[(x,412)]+[(x+2*h[1],412-2*h[0]) for h in u]
   co=['#dc423a','#00875e','#346dbe'][t//2];d.line(pts,width=2 if t%2 else 4,fill=co)
   label(*pts[-1],'LR'[t%2],16,co)
 label(40,669,'轨迹差异须结合方向与种子波动判断，不能单凭预测不同认定理解了语言。',18)
if __name__=='__main__':
 sys.exit(0)  # 本轮取消 MP4
 best=read('selection.json')['best'];langs=[g['tasks']['%02d'%k]['language'] for k in range(1,7)]
 view=View(600)
 if 'red' in sys.argv:
  movie(3,list(range(379)),pair);movie(4,[(0,k) for k in range(379)],solo)
 if 'all' in sys.argv:
  movie(5,[(j,k) for j in range(6) for k in range(0,379,2)],solo,10)
  history=[lines('../M2-013/metrics.jsonl'),lines('logs/metrics.jsonl')];movie(1,list(range(1,101)),curve,8)
  langdata=read('reports/language.json');movie(6,list(range(90)),language)
  panel=dict(np.load(P/'common.npz'));rows=lines('datasets/test/source.jsonl');ids=np.where(panel['task']=='01')[0]
  movie(2,list(range(len(ids)*5)),teach)
