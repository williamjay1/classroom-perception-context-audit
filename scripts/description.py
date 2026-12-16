"""CEPS unweighted counts for two descriptive examples and same-school gaps."""
from pathlib import Path
import argparse, itertools, json
from selection_ceps import read_ceps
import numpy as np

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-config',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    a = parser.parse_args()
    config = json.loads(a.source_config.read_text(encoding="utf-8-sig"))
    d, _ = read_ceps(config['ceps'])
    # Use the same pool as the item decomposition, then exclude the respondent.
    atm = d.classgood.where(d.rating.notna())
    group = atm.groupby(d.clsids)
    other = (group.transform('sum') - atm) / (group.transform('count') - 1)
    groups = d.loc[d.complete,['schids','clsids','class_mean']].drop_duplicates()
    assert len(groups) == 438
    gap = [abs(x-y) for _,v in groups.groupby('schids') for x,y in itertools.combinations(v.class_mean,2)]
    out = {'pairs':len(gap),'p25_median_p75':np.quantile(gap,[.25,.5,.75]).tolist()}
    for label,flag in [('own_atmosphere_at_least_3',d.classgood>=3),('other_mean_atmosphere_at_least_3',other>=3)]:
        n = int((flag & d.complete).sum())
        low = int((flag & d.complete & (d.classmategood<=2)).sum())
        out[label] = {'complete_cases':n,'kindness_1_or_2':low,'percent':low*100/n}
    f=d[d.complete]
    out['unweighted']=f[['age','rating','friendly','affect']].agg(['count','mean','std']).to_dict()
    a.output_dir.mkdir(exist_ok=True,parents=True)
    (a.output_dir/'ceps_description.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    main()

