from data import *
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm, ticker
from matplotlib.lines import Line2D
for name in ('msyh','msyhbd'):fm.fontManager.addfont('/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/cache/test-fonts/'+name+'.ttc')
mpl.rcParams.update({'font.family':fm.FontProperties(fname='/mnt/c/Windows/Fonts/msyh.ttc').get_name(),'axes.unicode_minus':False,'font.size':10})
navy='#162f47'; teal='#02847c'; orange='#df621d'; blue='#2566aa'; violet='#7752aa'; gray='#48637a'; red='#b82040'
fig=plt.figure(figsize=(15,11.6),facecolor='#f5f8fa')
def txt(x,y,s,size=11,color=navy,weight='normal'):
    fig.text(x,y,s,color=color,fontsize=size,fontweight=weight,va='center')
txt(.038,.962,'M2-007     /     DERIVED_ACTION      •      5 Hz',11,teal,'bold')
txt(.038,.918,'空载拖动   /   六轴观测与未来位置',22,navy,'bold')
txt(.645,.93,'479 组观测    →    407 个单步标签',14,navy,'bold')
txt(.645,.90,'34 段连续样本    ·    8 个完整的 50 步窗口',11,gray)
txt(.038,.862,'位置对比    /    度',12,navy,'bold')
txt(.716,.862,'C   单步增量    /    度',12,violet,'bold')
fig.legend(handles=[Line2D([0],[0],color=blue,lw=2,label='当前实测'),Line2D([0],[0],color=orange,lw=2,label='A  下一步'),Line2D([0],[0],color=teal,lw=2,label='B  第 5 步'),Line2D([0],[0],color=red,ls='',marker='x',label='A 超 URDF 范围')],ncol=4,bbox_to_anchor=(.68,.878),loc='upper right',frameon=False,fontsize=9.5,labelcolor=gray,columnspacing=1.5)
gs=fig.add_gridspec(6,2,left=.123,right=.968,bottom=.119,top=.831,hspace=.28,wspace=.13,width_ratios=(2.25,1))
t=(times[:,1]-read(R/'summary.json')['start_ns'])/1e9
names=['底座','肩部','肘部','腕俯仰','腕旋转','夹爪开度']
info=read(D/'analysis.json')
for j,name in enumerate(names):
    ax=fig.add_subplot(gs[j,0]);dx=fig.add_subplot(gs[j,1])
    middle=(ax.get_position().y0+ax.get_position().y1)/2
    txt(.038,middle+.01,f'J{j+1}  '+name,11,navy,'bold')
    txt(.038,middle-.016,'跨度 %.2f°'%np.ptp(deg[:,j]),9,gray)
    for a in (ax,dx):
        a.set_xlim(0,97);a.set_xticks([0,20,40,60,80,96])
        a.spines[:].set_visible(False);a.grid(color='#e2e9ef',lw=.6)
        a.yaxis.set_major_locator(ticker.MaxNLocator(4,min_n_ticks=3))
        a.tick_params(labelbottom=j==5,labelsize=8.5,colors=gray,length=0,pad=4)
        for i in np.flatnonzero(~ok):a.axvspan(t[i],t[i+1],color='#e1e6ed',alpha=.8,lw=0)
    dx.axhline(0,color='#b5a8d1',lw=.8)
    for g in parts:
        ax.plot(t[g],deg[g,j],color=blue,lw=1.25,marker='.',ms=2)
        for h,col in [(1,orange),(5,teal)]:
            if len(g)>h:ax.plot(t[g[:-h]],deg[g[h:],j],lw=1,marker='.',ms=2,color=col)
        if len(g)>1:dx.plot(t[g[:-1]],np.diff(deg[g,j]),lw=1.05,marker='.',ms=2,color=violet)
    lo,hi=info['axes'][j]['urdf_limits_rad']
    ix=src[(q[src+1,j]<lo-1e-8)|(q[src+1,j]>hi+1e-8)]
    ax.scatter(t[ix],deg[ix+1,j],s=15,color=red,marker='x',lw=.9,zorder=5)
txt(.123,.076,'主机时间（秒）    ·    各轴独立纵轴    ·    灰带为缺槽或异常间隔，所有曲线在此断开。',10,gray)
txt(.123,.045,'候选值按当前观测时刻对齐。B 展示未来序列中的第 5 步，C 为下一步减当前值。存储单位为弧度，全部标签由实测轨迹推导。',10,gray)
fig.savefig(D/'six_axes.png',dpi=145)
fig.savefig(D/'cache/preview.png',dpi=62)
