from ground_station.vision.litter import *
import json
torch.set_num_threads(4)
m=LitterDetector()
res={}
for p in sorted(Path('data/images/val').glob('*.jpg')):
 f=cv2.imread(str(p));h,w=f.shape[:2];truth=[]
 for line in Path('data/labels/val',p.stem+'.txt').read_text().splitlines():
  j,x,y,a,b=map(float,line.split())
  truth.append(dict(label=NAMES[int(j)],bbox=[round((x-a/2)*w),round((y-b/2)*h),round((x+a/2)*w),round((y+b/2)*h)]))
 base,review,scene=m.inspect(f)
 aug=[]
 for k in (1,2,3):
  a,r=m.detect(np.ascontiguousarray(np.rot90(f,k)),False,.18)
  for b in a+r:
   x,y,l,t=b['bbox']
   b['bbox']=[None,[w-t,x,w-y,l],[w-l,h-t,w-x,h-y],[y,h-l,t,h-x]][k]
   b['turn']=k;aug.append(b)
 res[p.name]=dict(base=base,review=review,scene=scene,truth=truth,aug=aug)
Path('results.json').write_text(json.dumps(res))
