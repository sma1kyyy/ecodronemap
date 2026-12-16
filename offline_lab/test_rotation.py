from consensus import fuse,restore
import numpy as np
for k in range(4):
 f=np.zeros((31,67));f[4:14,10:22]=1
 y,x=np.where(np.rot90(f,k))
 assert restore([x.min(),y.min(),x.max()+1,y.max()+1],k,67,31)==[10,4,22,14]
box=[20,22,60,55]
p=dict(bbox=box,candidate='wrapper',category_score=.74,conf=.72)
votes=[dict(p,turn=k) for k in range(1,4)]
def check(scene=[],base=[],extra=votes,review=[p]):
 return fuse(base,review,scene,extra,(100,100))[0]
assert len(check())==1
assert len(check(base=[p]))==1
assert not check(extra=votes[:1]*4)
assert not check(scene=[{'class':'quadcopter','bbox':box}])
assert not check(scene=[{'class':'tape','polygon':[[25,30],[50,30],[50,45],[25,45]]}])
assert not check(extra=[dict(v,bbox=[0,22,60,55]) for v in votes],review=[dict(p,bbox=[0,22,60,55])])
print('rotation and exclusion checks passed')
