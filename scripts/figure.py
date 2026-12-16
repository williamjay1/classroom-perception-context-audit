"""Create the CEPS forest plot from aggregate results only."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--results',type=Path,default=Path('results'))
 p.add_argument('--output-dir',type=Path,default=Path('figures'))
 args=p.parse_args()
 d=pd.read_csv(args.results/'paired.csv').set_index(['model','term'])
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'svg.fonttype':'none','axes.linewidth':.6})
 fig=plt.figure(figsize=(6.55,4.35))
 ax=fig.add_axes([.357,.145,.617,.705])
 ax.set_xlim(-.41,.4);ax.set_ylim(-.52,6.6)
 for k in ['left','right','top']:ax.spines[k].set_visible(False)
 ax.set_xticks([-.4,-.3,-.2,-.1,0,.1,.2,.3,.4])
 ax.tick_params(length=3,pad=4,labelsize=8.5)
 ax.set_yticks([])
 ax.grid(axis='x',lw=.45,color='#d4dbe0')
 ax.axvline(0,color='#536474',linewidth=.9,ls='--')
 ax.set_xlabel('Negative affect points per one rating point',labelpad=6)
 colors=['#154666','#ac471e']; marks=['o','s']
 leg=[Line2D([],[],color=c,marker=m,ms=5,lw=1.25, label=t) for c,m,t in zip(colors,marks,['A   Without school closeness','B   With school closeness'])]
 fig.legend(handles=leg,loc='upper center',bbox_to_anchor=(.50,1),frameon=False,ncol=2,fontsize=9.1,columnspacing=2.2,handlelength=2.2)
 def txt(y,s,b=False):
  ax.text(-.56,y,s,ha='left',va='center',transform=ax.get_yaxis_transform(),fontsize=9.4 if b else 9.1,fontweight='bold' if b else 'normal')
 txt(6.39,'Composite score',True)
 txt(2.48,'Peer treatment minus atmosphere',True)
 for y,t,term in [(5.59,'Within classes','W'),(4.60,'Between classes','B'),(3.61,'Between minus within','C'),(1.59,'Within classes','kind_minus_atm_within'),(.55,'Between classes','kind_minus_atm_mean')]:
  txt(y,t)
  for j,m in enumerate(['basic','joint']):
   r=d.loc[(('items_' if y<2 else '')+m,term)]
   ax.errorbar(r.estimate,y+.16-j*.32,xerr=[[r.estimate-r.ci95_low],[r.ci95_high-r.estimate]],fmt=marks[j],lw=1.35,capsize=2.3,color=colors[j],ms=5,markeredgewidth=.9,zorder=4)
 args.output_dir.mkdir(exist_ok=True,parents=True)
 for ext in ['pdf','svg']:fig.savefig(args.output_dir/('Figure1.'+ext),bbox_inches='tight',pad_inches=.05)
if __name__=='__main__':main()

