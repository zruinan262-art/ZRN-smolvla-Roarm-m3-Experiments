"""Redraw public figures. Run from any directory, with NumPy and Matplotlib."""
from pathlib import Path
import csv
import math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import PercentFormatter
from stats import read, interval

ROOT = Path(__file__).resolve().parent
NAVY, TEAL, BLUE, ORANGE = '#183954', '#007C74', '#436FA5', '#B25123'
GRAY, PALE, MUTED = '#657689', '#E3EAF0', '#95ACC3'
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.labelcolor': NAVY,
    'text.color': NAVY, 'axes.edgecolor': MUTED, 'xtick.color': NAVY,
    'ytick.color': NAVY, 'svg.fonttype': 'none', 'svg.hashsalt': 'M2-031',
    'figure.facecolor': 'white', 'axes.facecolor': 'white',
    'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False})


def canvas(number, title, note, height=5, panels=1):
    fig, axes = plt.subplots(panels, figsize=(10, height), squeeze=False)
    axes = axes[:, 0]
    fig.subplots_adjust(left=.115, right=.97, top=1-.99/height, bottom=.8/height, hspace=.22)
    fig.text(.04, 1-.28/height, f'{number:02}   /   {title}', fontsize=16, weight='bold')
    fig.text(.04, 1-.61/height, note, color=GRAY, fontsize=10)
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis='y', color=PALE, lw=.8)
    return fig, axes


def export(fig, name):
    target = ROOT/'figures'/name
    fig.savefig(target.with_suffix('.svg'), metadata={'Date': None})
    fig.savefig(target.with_suffix('.png'), dpi=220)
    plt.close(fig)


def architecture():
    fig, (ax,) = canvas(1, 'Experimental pipeline',
                       'Hardware supplies demonstrations. All policy and grasp evaluations shown here run offline.', 5.2)
    ax.axis('off')
    ax.set_position([.035,.065,.93,.75])
    def node(x, y, title, detail, color):
        rect = FancyBboxPatch((x, y), .28, .21, boxstyle='round,pad=.009,rounding_size=.02',
                              ec=color, fc=color+'0A', lw=1.3)
        ax.add_patch(rect)
        ax.text(x+.14,y+.135,title,ha='center',va='center',weight='bold',color=color)
        ax.text(x+.14,y+.064,detail,ha='center',va='center',fontsize=9)
    for i, line in enumerate([
        [('Human operation','Front + wrist + six joints'), ('Host-clock pairing','5 Hz • 12 successes'), ('LeRobot v3','Three view configurations')],
        [('Earlier demonstrations','36 hand-assisted episodes'), ('SmolVLA','Single-view checkpoints'), ('Closed-loop policy','RGB + joints + instruction')],
        [('Simulated geometry','Privileged ball position'), ('Bullet contacts','Limits + collision checks'), ('Independent evaluation','Lift • hold • release • settle')]]):
        y = .74-.35*i
        for j, (title, detail) in enumerate(line):
            node(.015+.345*j,y,title,detail,[TEAL, BLUE, NAVY][i])
        for x in [.303,.648]:
            ax.annotate('',xy=(x+.048,y+.105),xytext=(x,y+.105),
                        arrowprops=dict(arrowstyle='->',color=GRAY))
    ax.annotate('',xy=(.605,.257),xytext=(.848,.386),arrowprops=dict(arrowstyle='->',color=BLUE))
    ax.text(.105,.315,'No dual-camera fine-tuning in this evaluation',fontsize=9,color=GRAY)
    export(fig,'01_pipeline')


def offline():
    rows = read('offline.csv')
    fig,(ax,) = canvas(2,'Offline action prediction error',
                       'M2-017–020  /  Layout E • 352 shared windows • first five steps • lower is better')
    y = [float(r['mae_deg']) for r in rows]
    bars = ax.bar([r['predictor'] for r in rows], y, color=[GRAY, MUTED, ORANGE, BLUE, TEAL, BLUE],width=.62)
    ax.bar_label(bars,fmt='%.3f',padding=4)
    ax.set(ylim=(0,11.5),ylabel='Mean absolute joint error (°)')
    fig.text(.115,.045,'The hold baseline benefits from low-motion windows. Layout E was already used in prior analyses.',fontsize=9,color=GRAY)
    export(fig,'02_offline')


def geometry():
    rows = read('geometry.csv')
    values = np.array([[float(r[k]) for r in rows] for k in ('original','mount','candidate')])
    labels = ['Original\n123.059 mm','Installation reference\n126.059 mm','Simulation candidate\n136 mm']
    colors = [ORANGE,BLUE,TEAL]
    fig,(ax,) = canvas(3,'Shoulder height and table penetration',
                       'M2-029  /  12 matched episodes • fixed finger • median of episode maxima • table at zero',5.5)
    ax.plot(np.arange(3),values,color=MUTED,alpha=.5,lw=1,zorder=1)
    for j,series in enumerate(values):
        mid = np.median(series)
        ax.scatter([j]*12,series,color=colors[j],s=23,zorder=2)
        ax.hlines(mid,j-.17,j+.17,color=colors[j],lw=3)
        ax.text(j+.19,mid,f'{mid:.2f}',va='center',weight='bold')
    ax.set(xticks=range(3),xticklabels=labels,xlim=(-.43,2.46),ylim=(0,46),ylabel='Penetration (mm)')
    export(fig,'03_geometry')
    fig,(ax,) = canvas(4,'Residual error by phone demonstration',
                       'M2-029  /  Identical joint sequences • only vertical reference changes • zero denotes clearance or contact')
    x=np.arange(12)
    for j,series in enumerate(values):
        ax.bar(x+(j-1)*.26,series,width=.245,color=colors[j],label=labels[j].split('\n')[1])
    ax.set(xticks=x,xticklabels=[r['episode'] for r in rows],ylabel='Peak penetration (mm)',ylim=(0,49))
    ax.legend(loc='upper right',ncol=3,fontsize=9)
    fig.text(.11,.035,'Episode ID  /  EP-014 remains 29.76 mm below the table at the 136 mm candidate.',color=GRAY,fontsize=9)
    export(fig,'04_episodes')


def friction():
    trials = {r['name']:r for r in read('../M2-030/trials.csv')}
    groups = [0.51,.4,.6,.8,1.,1.2,1.5,2.]
    fig,(ax,) = canvas(5,'Effective friction at the inner pads',
                      'M2-030  /  240 Hz • three fixed positions per coefficient • coefficients are exploratory assumptions',5.3)
    for i,mu in enumerate(groups):
        names = [f'friction{i}_{j}' for j in range(3)]
        if i == 4:
            names[0]='skin1'
        runs = [trials[n] for n in names]
        assert all(float(r['mu']) == mu for r in runs)
        k = sum(r['pick']=='True' for r in runs)
        low,high = interval(k,3)
        ax.vlines(mu,low,high,color=MUTED,lw=3)
        ax.scatter(mu,k/3,color=ORANGE if i==0 else TEAL,s=65,zorder=3)
        ax.text(mu,k/3+.065,f'{k}/3',ha='center',fontsize=9)
    ax.set(ylim=(-.03,1.17),xticks=sorted(groups),ylabel='Accepted grasp rate',
           xlabel='Effective friction coefficient μ (unitless)')
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    fig.text(.115,.028,'Bars show descriptive Wilson 95% intervals. Orange marks the original 0.51 contact coefficient.',fontsize=9,color=GRAY)
    export(fig,'05_friction')


def comparison():
    rows=read('summary.csv')
    n=rows[0]['n']
    fig,(ax,) = canvas(6,'Control and handover thresholds',
                       f'M2-031  /  {n} paired scenes per arm • placement intervals are marginal Wilson 95% intervals',5.7)
    x=np.arange(len(rows))
    for shift,field,label,color in [(-.22,'near','Within 50 mm',MUTED),(0,'pick','Accepted grasp',BLUE),(.22,'placed','Placed',TEAL)]:
        y=np.array([int(r[field])/int(n) for r in rows])
        ax.bar(x+shift,y,.2,label=label,color=color)
        if field=='placed':
            ax.vlines(x+shift,[float(r['placed_lo']) for r in rows],[float(r['placed_hi']) for r in rows],lw=1.6,color=NAVY)
            for j,r in enumerate(rows):
                ax.text(j+shift,float(r['placed_hi'])+.025,r[field],ha='center',fontsize=9)
    ax.set(xticks=x,xticklabels=['A\nGeometry','B\nPolicy','C\n165 mm','D\n100 mm','E\n50 mm','F\n25 mm','H\nWaypoint'],
           ylim=(0,1.28),ylabel='Fraction of paired trials')
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_yticks(np.linspace(0,1,6))
    ax.legend(ncol=3,loc='upper center')
    fig.text(.115,.027,'Numbers denote placements. G reconstructs the C switch state and contributes no additional independent scenes.',color=GRAY,fontsize=9)
    export(fig,'06_controllers')


def failures():
    rows=read('outcomes.csv')
    fig,(ax,) = canvas(7,'Outcomes and first unmet criteria',
                       'M2-031  /  30 scenes per group • one outcome per attempt • safety vetoes take precedence',5.6)
    groups='ABCDEFH'
    bottom=np.zeros(7)
    for field,color in [('placed',TEAL),('transfer/release',BLUE),('hold','#8e79a6'),('lift','#ceb07b'),
                        ('bilateral','#ba92bb'),('contact','#96acbd'),('approach','#e5c581'),('safety',ORANGE)]:
        counts=np.array([sum(int(r['count']) for r in rows if r['group']==g and r['outcome']==field) for g in groups])
        if counts.sum():
            ax.bar(list(groups),counts,bottom=bottom,label=field.capitalize(),color=color,width=.68)
            bottom+=counts
    assert np.all(bottom==30)
    ax.set(ylim=(0,30),ylabel='Scenes',xlabel='Controller group')
    fig.subplots_adjust(right=.76)
    ax.legend(loc='center left',bbox_to_anchor=(1.,.5),fontsize=10)
    fig.text(.115,.022,'Safety includes raw commands outside limits even if clipping prevented a physical violation.',color=GRAY,fontsize=9)
    export(fig,'07_outcomes')


def trajectory():
    series=np.genfromtxt(ROOT/'skin1.csv',delimiter=',',skip_header=1).T
    time,height,angle,fixed,moving,slip=series
    ref=next(r for r in read('rescore.csv') if r['name']=='skin1')
    fig,axes=canvas(8,'Ball motion and finger contact during one placement',
                    'M2-030 skin1  /  Geometry control • 240 Hz solver • plotted at 60 Hz plus event boundaries',8.1,4)
    for ax,signal,label,color in zip(axes,[height,angle,fixed,slip],['Ball Z (mm)','J6 (°)','Normal (N)','Slip (mm)'],[BLUE,TEAL,BLUE,ORANGE]):
        for key,shade in [('hold_start',TEAL),('release_s',ORANGE)]:
            ax.axvline(float(ref[key]),ls='--',color=shade,lw=1)
        ax.plot(time,signal,color=color,lw=1.6,label='Fixed finger')
        ax.set(ylabel=label,xlim=(0,time[-1]))
        ax.set_ylim(bottom=0,top=max(np.nanmax(signal)*1.22,1))
        if ax!=axes[-1]:
            ax.set_xticklabels([])
    axes[0].text(float(ref['hold_start'])+.1,106,'Lift ≥ 20 mm',color=TEAL,fontsize=9)
    axes[0].text(float(ref['release_s'])+.08,106,'Release',color=ORANGE,fontsize=9)
    axes[0].axhline(22.5,ls=':',lw=1,color=GRAY)
    axes[2].plot(time,moving,color=ORANGE,label='Moving finger',lw=1.2)
    axes[2].set_ylim(0,max(fixed.max(),moving.max())*1.25)
    axes[2].legend(loc='upper left',fontsize=9)
    axes[-1].set_xlabel('Simulation time (s)')
    fig.text(.115,.019,'Slip is measured in the fixed-finger frame during continuous unsupported lift. Blank segments have no slip estimate.',fontsize=9,color=GRAY)
    export(fig,'08_trajectory')


if __name__ == '__main__':
    architecture()
    offline()
    geometry()
    friction()
    trajectory()
    comparison()
    failures()
