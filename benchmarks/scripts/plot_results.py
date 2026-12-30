#!/usr/bin/env python3
"""Recreate manuscript figures from preserved numeric records; no hardware access."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
FIG = ROOT / 'figures'
FIG.mkdir(exist_ok=True)
BLUE, ORANGE, TEAL, GRAY = '#195a85', '#c56824', '#247a68', '#5c6370'
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 8,
    'axes.labelsize': 8, 'axes.titlesize': 9, 'legend.fontsize': 7,
    'xtick.labelsize': 7, 'ytick.labelsize': 7,
    'axes.spines.top': False, 'axes.spines.right': False,
    'axes.linewidth': .6, 'grid.linewidth': .4, 'grid.alpha': .22,
    'pdf.fonttype': 42, 'ps.fonttype': 42,
    'savefig.dpi': 220,
})

def read(name):
    with (DATA/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def save(fig, name):
    fig.savefig(FIG/(name+'.pdf'), bbox_inches='tight', pad_inches=.025)
    fig.savefig(FIG/(name+'.png'), bbox_inches='tight', pad_inches=.025)
    plt.close(fig)

backlog = read('afe_backlog.csv')
fig, (ax, az) = plt.subplots(2, 1, figsize=(3.45, 2.75), sharex=True,
    gridspec_kw={'height_ratios':[2.1, 1], 'hspace':.15})
for file_id, color, marker, label in [('F10',ORANGE,'o','SE/BSS on (F10)'),
                                      ('F11',BLUE,'s','SE off (F11)'),
                                      ('F12',TEAL,'^','SE off (F12)')]:
    rows=[r for r in backlog if r['file']==file_id]
    xx=[float(r['elapsed_ms'])/1000 for r in rows]
    yy=[float(r['backlog_ms']) for r in rows]
    ax.plot(xx, np.array(yy)/1000, color=color, marker=marker, ms=2.6,
            lw=1.05, label=label)
    if file_id!='F10':
        az.plot(xx,yy,color=color,marker=marker,ms=2.6,lw=.75)
ax.set_ylabel('Backlog (s)'); ax.set_ylim(-.3,8.2)
ax.set_yticks([0,2,4,6,8]); ax.grid(axis='y')
ax.legend(loc='upper left', frameon=False, handlelength=1.7, labelspacing=.3)
az.set_ylabel('Zoom (ms)'); az.set_xlabel('Elapsed time since first snapshot (s)')
az.set_yticks([0,32]); az.set_ylim(-6,39); az.grid(axis='y'); az.set_xlim(0,64)
fig.subplots_adjust(left=.16,right=.99,bottom=.15,top=.99)
save(fig,'afe_backlog')

resident=read('resident_48.csv'); idle=read('idle_30.csv')
fig,(a,b)=plt.subplots(1,2,figsize=(7.16,2.4),gridspec_kw={'width_ratios':[.9,1.5]})
for pos,mode,color in [(1,'AUTO',BLUE),(2,'MMQ',ORANGE)]:
    vals=[float(r['wall_ms']) for r in resident if r['mode']==mode]
    box=a.boxplot([vals],positions=[pos],widths=.48,showfliers=False,
                  patch_artist=True,medianprops={'color':'black','lw':1.3},
                  boxprops={'linewidth':.8},whiskerprops={'lw':.8},capprops={'lw':.8})
    box['boxes'][0].set(facecolor=color,alpha=.16)
    for j,v in enumerate(vals):
        a.scatter(pos+((j%8)-3.5)*.035,v,s=11,color=color,alpha=.75,edgecolor='white',lw=.25,zorder=4)
    a.text(pos,212,f'{np.median(vals):.3f} ms',ha='center',fontsize=8,color=color)
a.set_xticks([1,2],['AUTO','Forced MMQ']); a.set_xlim(.5,2.5)
a.set_ylim(128,224); a.set_ylabel('Inference wall time (ms)'); a.grid(axis='y')
a.set_title('(a) Resident backend comparison',loc='left',pad=9)
pauses=[0,2,5,10,20]
for mode,color,marker,offset,label in [('dynamic',ORANGE,'o',-.09,'Dynamic clocks'),
                                      ('fixed',BLUE,'s',.09,'Fixed CPU + GPU')]:
    groups=[[float(r['inference_ms']) for r in idle if r['mode']==mode and float(r['pause_s'])==p] for p in pauses]
    med=np.array([np.median(g) for g in groups]); low=np.array([min(g) for g in groups]); high=np.array([max(g) for g in groups])
    xx=np.arange(5)+offset
    b.errorbar(xx,med,yerr=[med-low,high-med],color=color,marker=marker,
               ms=3.6,lw=1.1,capsize=3,label=label)
b.set_xticks(np.arange(5),[str(p) for p in pauses]); b.set_xlabel('Idle interval before inference (s)')
b.set_ylabel('Inference wall time (ms)'); b.set_ylim(145,355); b.grid(axis='y')
b.set_title('(b) Idle-clock intervention (n = 3 per point)',loc='left',pad=9)
b.legend(loc='upper left',frameon=False,fontsize=7)
fig.subplots_adjust(left=.065,right=.992,bottom=.22,top=.84,wspace=.34)
save(fig,'asr_controls')

# Reported physical session (C10 m26). Nested quantities are shown separately.
fig,ax=plt.subplots(figsize=(3.48,2.1))
asr,router,qwen,total=1.787,.036332,14.463,16.290
ax.barh(1,asr,left=0,color=BLUE,height=.34,label='ASR')
ax.barh(1,router,left=asr,color=GRAY,height=.34,label='Routing / remainder')
ax.barh(1,qwen,left=asr+router,color=ORANGE,height=.34,label='Qwen')
ax.barh(1,total-asr-router-qwen,left=asr+router+qwen,color=GRAY,height=.34)
ax.text(.9,1.34,'ASR\n1.787 s',ha='center',va='bottom',fontsize=7,color=BLUE)
ax.text(asr+router+qwen/2,1,'Qwen 14.463 s (88.8%)',ha='center',va='center',fontsize=7,color='white')
ax.barh(0,12.236,left=asr+router,color='#ded7cd',edgecolor=ORANGE,height=.24,linewidth=.7)
ax.text(asr+router+12.236/2,0,'TTFT 12.236 s (inside Qwen)',ha='center',va='center',fontsize=6.8)
ax.plot([asr+router,asr+router],[.17,.8],color=GRAY,ls=':',lw=.6)
ax.set_yticks([1,0],['Pipeline','Nested\ninterval']); ax.set_xlim(0,17.1)
ax.set_xticks([0,4,8,12,16]); ax.set_ylim(-.6,2)
ax.set_xlabel('Elapsed time after audio_end (s)'); ax.grid(axis='x')
ax.spines['left'].set_visible(False); ax.tick_params(axis='y',length=0)
fig.subplots_adjust(left=.18,right=.99,bottom=.24,top=.98)
save(fig,'response_budget')
print('Wrote 3 PDF figures and matching PNG previews.')
