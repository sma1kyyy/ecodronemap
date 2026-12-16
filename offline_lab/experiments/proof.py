from pathlib import Path
import cv2 as cv,numpy as np,json,sys
sys.path.insert(0,'..')
from consensus import fuse
from score import iou
rows=[];report=[]
for name,v in json.load(open('results.json')).items():
 im=cv.imread('data/images/val/'+name);h,w=im.shape[:2]
 a,_,_=fuse(v['base'],v['review'],v['scene'],v['aug'],im.shape)
 for b in a[len(v['base']):]:
  x,y,r,t=b['bbox'];l=max(0,x-85);u=max(0,y-65)
  matched=any(q['label']==b['class'] and iou(b,q)>=.5 for q in v['truth'])
  b.update(image=name,matched=matched)
  report.append(b)
  pic=im.copy();cv.rectangle(pic,(x,y),(r,t),(127,225,65) if matched else (10,185,245),3)
  crop=pic[u:t+65,l:r+85]
  k=min(360/crop.shape[1],240/crop.shape[0]);f=cv.resize(crop,None,fx=k,fy=k)
  card=np.full((278,380,3),32,np.uint8);card[:f.shape[0],:f.shape[1]]=f
  cv.putText(card,name+' / '+b['class']+(' / match' if matched else ' / unlabelled'),(10,260),0,.55,(255,255,255),1,cv.LINE_AA)
  rows.append(card)
cv.imwrite('comparison.jpg',np.vstack([np.hstack(rows[:2]),np.hstack(rows[2:])]))
Path('changes.json').write_text(json.dumps(report,indent=2))
