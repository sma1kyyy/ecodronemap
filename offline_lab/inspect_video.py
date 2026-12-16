import os,sys,json
from pathlib import Path
os.environ['YOLO_OFFLINE']='true'
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import cv2,torch
torch.set_num_threads(3)
from ground_station.vision.litter import LitterDetector
model=LitterDetector('cpu')
src,out=map(Path,sys.argv[1:3])
cap=cv2.VideoCapture(str(src))
if not cap.isOpened():raise ValueError(src)
out.mkdir(exist_ok=True,parents=True)
fps=cap.get(5);n=0;rows=[]
while cap.grab():
    if n%max(1,round(fps/3))==0:
        ok,f=cap.retrieve()
        if not ok: raise ValueError(n)
        front=len(sys.argv)>3 and n/fps<float(sys.argv[3])
        if '--multi' in sys.argv and not front:
            from consensus import inspect
            a,r,s=inspect(model,f)
        else:
            a,r,s=model.inspect(f,front)
        rows.append(dict(frame=n,time_s=n/fps,accepted=a,review=r,scene=s))
    n+=1
cap.release()
(out/'observations.json').write_text(json.dumps(rows,ensure_ascii=False,default=lambda x:x.tolist()))
print(len(rows),sum(len(x['accepted']) for x in rows))
