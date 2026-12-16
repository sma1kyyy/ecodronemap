import json
from pathlib import Path
from collections import Counter
def iou(a,b):
 x,y,r,t=a['bbox'];u,v,s,m=b['bbox']
 area=max(0,min(s,r)-max(x,u))*max(0,min(m,t)-max(y,v))
 return area/max(1,(r-x)*(t-y)+(s-u)*(m-v)-area)
def score(results,verbose=False):
 stats=Counter();classes=Counter()
 for name,z in results.items():
  truth=z['truth'].copy()
  for b in sorted(z['base'],key=lambda x:-x['conf']):
   match=max((v for v in truth if v['label']==b['class']),key=lambda v:iou(v,b),default=None)
   if match and iou(match,b)>=.5:truth.remove(match);stats['ok']+=1;classes[b['class']]+=1
   else:
    stats['fp']+=1
    if verbose:print(name,'fp',b['class'],b['conf'],b['bbox'])
  stats['miss']+=len(truth)
  if verbose:
   for v in truth:
    print(name,v['label'],[(b.get('turn',0),b.get('candidate'),b.get('category_score'),b.get('conf')) for b in z['base']+z['review']+z['aug'] if iou(b,v)>=.5])
 print(stats,classes)
if __name__=='__main__':score(json.loads(Path('results.json').read_text()),True)
