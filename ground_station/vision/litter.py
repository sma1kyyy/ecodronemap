"""Station and replay inference. No flight commands or remote model downloads."""
import os
os.environ.setdefault('YOLO_OFFLINE','true')
import threading
from pathlib import Path
import cv2
import numpy as np
import torch
from ultralytics import YOLO

WEIGHTS = Path(__file__).resolve().parents[2] / 'AICode'
NAMES = ('can','bottle','wrapper','paper','other')


def overlap(a,b):
    x,y,r,t=a
    u,v,s,m=b
    area=max(0,min(s,r)-max(x,u))*max(0,min(m,t)-max(y,v))
    return area/max(1,min((r-x)*(t-y),(s-u)*(m-v)))


class LitterDetector:
    def __init__(self, device='auto'):
        self.device=('cuda:0' if torch.cuda.is_available() else 'cpu') if device=='auto' else device
        for name in ('team_best_4class.pt','front_items.pt','objects.ts'):
            if not (WEIGHTS/name).is_file():
                raise FileNotFoundError(WEIGHTS/name)
        self.general=YOLO(str(WEIGHTS/'team_best_4class.pt'),task='detect')
        self.front=YOLO(str(WEIGHTS/'front_items.pt'),task='detect')
        self.head=torch.jit.load(str(WEIGHTS/'objects.ts'),map_location=self.device).eval()
        from ground_station.vision.context import Context
        self.context=Context(self.device)
        self.lock=threading.Lock()

    def _proposals(self,frame,front,threshold):
        model=self.front if front else self.general
        result=model.predict(frame,device=self.device,imgsz=640 if front else 800,
                             conf=threshold,agnostic_nms=True,iou=.45,verbose=False,max_det=40)[0]
        return [dict(bbox=[int(x),int(y),int(r),int(b)],conf=round(p,4),
                     source='front' if front else 'general',
                     **{'class':result.names[int(k)]}) for x,y,r,b,p,k in result.boxes.data.cpu().tolist()]

    def _identify(self,frame,rows):
        crops=[]
        valid=[]
        h,w=frame.shape[:2]
        for row in rows:
            row['material']=row['class']
            x,y,r,b=row['bbox']
            dx,dy=round((r-x)*.04),round((b-y)*.04)
            cut=frame[max(0,y-dy):min(h,b+dy),max(0,x-dx):min(w,r+dx)]
            if not cut.size or min(cut.shape[:2])<12:continue
            crops.append(cv2.resize(cut,(160,160))[:,:,::-1])
            valid.append(row)
        if not crops:return
        x=torch.as_tensor(np.stack(crops),device=self.device).permute(0,3,1,2).float()/255
        # One batched pass; cap the memory used for crowded scenes.
        batches=[]
        for chunk in x.split(8):
            rotated=torch.cat([chunk.rot90(k,(2,3)) for k in range(4)])
            batches.append(self.head(rotated).reshape(4,len(chunk),-1).mean(0))
        logits=torch.cat(batches)
        for row,prob in zip(valid,logits.softmax(1).cpu().numpy()):
            k=int(prob.argmax())
            row.update(candidate=NAMES[k],category_score=round(float(prob[k]),4))

    @torch.inference_mode()
    def detect(self,frame,forward=False,threshold=.32):
        if frame is None or frame.ndim!=3 or frame.shape[2]!=3 or not frame.size:
            raise ValueError('Expected non-empty BGR frame')
        with self.lock:
            dedicated=self._proposals(frame,True,max(.48,threshold)) if forward else []
            general=self._proposals(frame,False,threshold)
            self._identify(frame,general)
        accepted=list(dedicated)
        review=[]
        for row in general:
            if any(overlap(row['bbox'],d['bbox'])>.55 for d in dedicated):continue
            score=row.get('category_score',0)
            sure=score>=(.70 if forward else .55) and row.get('candidate')!='other'
            if forward and row['conf']<.58:sure=False
            if sure:
                row['class']=row['candidate']
                row['detector_score']=row['conf']
                row['conf']=min(row['conf'],score)
                accepted.append(row)
            else:
                review.append(row)
        return accepted,review

    def inspect(self,frame,forward=False,threshold=.32):
        from ground_station.vision.context import obstructs
        accepted,review=self.detect(frame,forward,threshold)
        with self.lock:
            scene=self.context.detect(frame,forward)
        accepted=[row for row in accepted if not obstructs(row,scene)]
        review=[row for row in review if not obstructs(row,scene)]
        scene=[row for row in scene if row['class']!='bottle' or not any(overlap(row['bbox'],v['bbox'])>.45 for v in accepted)]
        return accepted,review,scene
