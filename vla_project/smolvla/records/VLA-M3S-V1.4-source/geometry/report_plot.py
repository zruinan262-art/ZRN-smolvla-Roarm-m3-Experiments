"""以模型空间展示抓放假设、模型原始输出、位置分歧和误差敏感性。"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm, matplotlib.patches as patches
from pathlib import Path
import json,numpy as np
for f in ['/mnt/c/Windows/Fonts/msyh.ttc','/mnt/c/Windows/Fonts/simhei.ttf']:
 if Path(f).exists():
  fm.fontManager.addfont(f)
  plt.rcParams['font.family']=fm.FontProperties(fname=f).get_name();break
plt.rcParams.update({'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#bbcbd1','axes.labelcolor':'#374e5e','text.color':'#112e40','xtick.color':'#385165','ytick.color':'#385165'})
def load(f):return json.loads(Path(f).read_text())
a=load('candidate.json');z=np.load('candidate.npz')
st=a['world_screen']['stages']
t=z['tcp_mm'];m=z['ball_assumed_mm']
pose=load(next(Path('/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.e3qd4_33').glob('trajectory-audit.*.json')))
pred=1000*np.array([s['tcp_m'] for s in pose['scene_review']['sdk_j6_only__identity']['geometry']['samples']])
blue='#176FB1';green='#008574';red='#C74438';orange='#B76A00'
fig=plt.figure(figsize=(14.5,8.4),facecolor='#fbfcfe')
fig.text(.05,.92,'红球入左框   /   离线轨迹与实机误差',size=22,weight='bold')
fig.text(.05,.873,'VLA–M3S–V1.4      •      固定工作区      •      所有距离以 mm 计      •      仅用于离线诊断',size=11,color='#536D7B')
ax=fig.add_axes([.07,.20,.44,.60])
ax.set_title('俯视图     两条路径的决策来源不同',loc='left',size=14,pad=14)
for b in load('scene.json')['boxes'][-2:]:
 c=np.array(b['center_m'])*1000;w,h,_=1000*np.array(b['size_m'])
 ax.add_patch(patches.Rectangle(c[:2]-[w/2,h/2],w,h,facecolor='#edf1f4',edgecolor='#96aab4',linestyle='--'))
 ax.text(*c[:2]+[0,43],'左框包络' if c[1]>0 else '右框包络',ha='center',size=10,color='#526c7b')
ax.plot(*t[:,:2].T,color=green,lw=2,label='几何基线 TCP')
ax.plot(*pred[:,:2].T,color=blue,lw=2.7,label='SmolVLA 首块 TCP')
ax.scatter(*pred[-1,:2],c=blue,s=38,zorder=4)
ax.scatter(*t[0,:2],c='#112e40',s=26,zorder=4)
ax.annotate('起点',t[0,:2],xytext=(7,-3),textcoords='offset points')
ax.scatter(*a['release_mm'][:2],marker='x',s=86,c=green,zorder=4)
ax.add_patch(patches.Circle(a['target_mm'][:2],18,color=red,alpha=.88,zorder=4))
ax.text(185,56,'假设球位',ha='center',color=red)
ax.text(167,-175,'预测末点',color=blue)
ax.set(xlabel='X   朝桌内',ylabel='Y   朝左侧',xlim=(77,500),ylim=(-246,246))
ax.set_aspect('equal',adjustable='datalim');ax.grid(alpha=.16);ax.legend(loc='upper left',frameon=False,fontsize=10)
ax2=fig.add_axes([.585,.56,.36,.24])
ax2.set_title('侧向位置分歧     同一路径的下降净空',loc='left',size=14,pad=12)
data=load('sensitivity.json')['candidate']['18']
values=[min(data[key]['vertical_approach_min_mm']) for key in ('A','mid','B')]
ax2.barh([2,1,0],values,color=[red,green,red],height=.48)
for j,v in enumerate(values):ax2.text(v+(.28 if v>0 else -.28),2-j,f'{v:+.2f}',ha='left' if v>0 else 'right',va='center')
ax2.axvline(0,c='#243f4f',lw=1)
ax2.set(yticks=[2,1,0],yticklabels=['A   Y=35.6','中点   Y=22.0','B   Y=8.0'],xlim=(-10.5,9),xlabel='夹指至球面最小距离，负值表示几何穿入')
ax3=fig.add_axes([.585,.185,.36,.20])
ax3.set_title('最低活动连杆高度     复原 → 抓取 → 释放 → 复原',loc='left',size=13,pad=10)
ax3.plot(z['moving_mesh_low_mm'],lw=2,c=green)
ax3.axhline(0,color='#112e40',lw=1)
i=np.argmin(z['moving_mesh_low_mm']);v=z['moving_mesh_low_mm'][i]
ax3.annotate(f'最低 {v:.1f}',xy=(i,v),xytext=(i-240,45),arrowprops=dict(arrowstyle='->',color=orange),color=orange)
ax3.set(xlabel='模型插值采样点',ylim=(-6,130),xlim=(0,len(t)-1))
fig.text(.05,.052,'假设球直径 36 mm，接触后刚性随动。SmolVLA 使用 SDK 开度输入，输出暂按模型弧度解释。两条路径均未下发。',color='#486471',size=11)
fig.savefig('overview.png',dpi=150);fig.savefig('overview.pdf')
fig.savefig('check.png',dpi=65)
