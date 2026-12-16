"""Optional second pass for offline nadir recordings. Does not alter live inference."""
import numpy as np
from ground_station.vision.litter import overlap
from ground_station.vision.context import obstructs

def restore(box,k,w,h):
    x,y,r,b=box
    return [box,[w-b,x,w-y,r],[w-r,h-b,w-x,h-y],[y,h-r,b,h-x]][k]

def fuse(base,review,scene,aug,shape):
    accepted=list(base)
    remaining=list(review)
    pool=sorted([*review,*aug],key=lambda b:-b.get('category_score',0))
    for row in pool:
        label=row.get('candidate')
        if not label or label=='other' or row.get('category_score',0)<.5:continue
        if any(overlap(row['bbox'],v['bbox'])>.45 for v in accepted):continue
        votes={}
        for v in pool:
            if v.get('candidate')!=label or v.get('category_score',0)<.4:continue
            if overlap(row['bbox'],v['bbox'])<.7:continue
            votes.setdefault(v.get('turn',0),v)
        if len(votes)<3:continue
        score=float(np.median([v['category_score'] for v in votes.values()]))
        det=float(np.median([v.get('detector_score',v['conf']) for v in votes.values()]))
        if score<.5 or det<.4:continue
        box=np.rint(np.median([v['bbox'] for v in votes.values()],axis=0)).astype(int).tolist()
        proposal={'class':label,'source':'rotation','conf':round(min(det,score),4),
                  'bbox':box,'turns':sorted(votes),'category_score':score,'detector_score':det}
        h,w=shape[:2]
        x,y,r,b=box
        if min(x,y,w-r,h-b)<3:continue
        if obstructs(proposal,[v for v in scene if v['class']!='tape']):continue
        # A narrow tape strip can cross a real object. Only allow strong multi-view evidence.
        if obstructs(proposal,scene):
            if score<.85 or det<.60:continue
        elif len(votes)<4:continue
        accepted.append(proposal)
        remaining=[v for v in remaining if overlap(v['bbox'],box)<.55]
    return accepted,remaining,scene

def inspect(model,frame):
    a,r,s=model.inspect(frame,False)
    h,w=frame.shape[:2];aug=[]
    for k in (1,2,3):
        more,uncertain=model.detect(np.ascontiguousarray(np.rot90(frame,k)),False,.18)
        for v in more+uncertain:
            aug.append(dict(v,turn=k,bbox=restore(v['bbox'],k,w,h)))
    return fuse(a,r,s,aug,frame.shape)
