"""CEPS paired changes and simultaneous item models. Produces aggregate data only."""
import argparse,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
import stats_reanalysis as a

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--source-config',type=Path,required=True)
 p.add_argument('--output-dir',type=Path,required=True)
 args=p.parse_args()
 a.SOURCES.update({k:Path(v).resolve() for k,v in json.loads(args.source_config.read_text(encoding="utf-8-sig")).items()})
 d,f=a.load_ceps()
 pool=d[d.class_score.notna()].copy()
 for c,ab in [('classmategood','kind'),('classgood','atm')]:
  a.group_scores(pool,c,'class_key',ab)
  for lev in ['_within','_mean']:
   f[ab+lev]=pool.loc[f.index,ab+lev]
 assert len(f)==17991 and len(pool)==19172
 group=pd.factorize(f.school_key)[0]
 G=int(group.max()+1)
 def fit(names):
  formula='distress_score ~ '+' + '.join(names)+' + '+a.CEPS_CONTROLS+' + C(school_key)'
  r,m=a.formula_fit(f,formula,'sweight',{})
  # Weighted normal equations. Use the same CR1 multiplier as each fitted covariance.
  # Each column gives that school's contribution to all parameter estimates.
  n,k=m.model.wexog.shape
  assert n==len(f) and r['rank']==k
  H=m.model.pinv_wexog*m.wresid.to_numpy()[None,:]
  psi=np.stack([np.bincount(group,weights=row) for row in H])
  psi*=np.sqrt((G/(G-1))*((n-1)/(n-k)))
  assert np.max(np.abs(psi@psi.T-m.cov_params().to_numpy()))<1e-8
  return {c:np.r_[m.params[c],psi[j]] for j,c in enumerate(m.params.index) if c in names}
 rows=[]
 def add(model,label,v,family=''):
  est=v[0];se=np.linalg.norm(v[1:]);t=stats.t.ppf(.975,G-1)
  rows.append(dict(model=model,term=label,n=len(f),schools=G,estimate=est,se=se,ci95_low=est-t*se,ci95_high=est+t*se,p_two_sided=2*stats.t.sf(abs(est/se),G-1),family=family))
 score=['class_within','class_mean']
 close=['class_school_within','class_school_mean']
 mw,mb=score
 basic=fit(score);joint=fit(score+close)
 for model,co in [('basic',basic),('joint',joint),('joint_minus_basic',{k:joint[k]-basic[k] for k in score})]:
  for lab,v in [('W',co[mw]),('B',co[mb]),('C',co[mb]-co[mw])]:
   add(model,lab,v,'adjustment' if model=='joint_minus_basic' else '')
 for model,extra in [('items_basic',[]),('items_joint',close)]:
  items=['kind_within','kind_mean','atm_within','atm_mean']
  co=fit(items+extra)
  for k in items:add(model,k,co[k])
  for lev in ['within','mean']:
   add(model,'kind_minus_atm_'+lev,co['kind_'+lev]-co['atm_'+lev],'item')
  for prefix in ['kind','atm']:
   add(model,prefix+'_contrast',co[prefix+'_mean']-co[prefix+'_within'])
 # Coefficients in a model containing the raw individual score and its mean.
 raw=fit(['class_score','class_mean','school_score','class_school_mean'])
 assert np.max(np.abs((joint[mb]-joint[mw])-raw[mb]))<1e-8
 # Comparison restricted to same school and grade with identical complete cases.
 f['school_grade']=f.school_key.astype(str)+'_'+f.grade9.astype(str)
 for model,extra in [('school_grade_basic',[]),('school_grade_joint',close)]:
  eq='distress_score ~ '+' + '.join(score+extra)+' + '+a.CEPS_CONTROLS.replace('C(grade9) + ','')+' + C(school_grade)'
  t,fitg=a.formula_fit(f,eq,'sweight',{'class_support':(mw,mb)})
  assert t['rank']==t['columns']
  for lab,e in [('W',t['terms'][mw]),('B',t['terms'][mb]),('C',t['contextual_associations']['class_support'])]:
   rows.append(dict(model=model,term=lab,n=len(f),schools=G,**e,family=''))
 print('School by grade groups, groups with multiple classes',f.school_grade.nunique(),int((f.groupby('school_grade').class_key.nunique()>1).sum()))
 out=pd.DataFrame(rows)
 for fam in ['item','adjustment']:
  idx=out.family==fam
  out.loc[idx,'p_holm']=multipletests(out.loc[idx,'p_two_sided'],method="holm")[1]
 args.output_dir.mkdir(parents=True,exist_ok=True)
 out.to_csv(args.output_dir/'paired.csv',index=False)
 print(out.round(5).to_string(index=False))
if __name__=='__main__': main()

