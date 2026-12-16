import pycolmap as pc,cv2 as cv,numpy as np,json
from pathlib import Path
def make(root,dest):
 cv.setNumThreads(3)
 d=root/'opt'
 r=max((pc.Reconstruction(x) for x in (d/'models').iterdir() if x.is_dir()),key=lambda x:x.num_reg_images())
 obs={a['frame']:a for a in json.loads((d/'observations.json').read_text())}
 P=np.array([p.xyz for p in r.points3D.values() if p.error<1.6 and p.track.length()>=3])
 rng=np.random.default_rng(42)
 ims=sorted(r.images.values(),key=lambda i:i.name)
 axis=np.median([i.cam_from_world().matrix()[2,:3] for i in ims],axis=0)
 tol=np.linalg.norm(np.ptp(np.percentile(P,[10,90],axis=0),axis=0))*.007
 best=[]
 for _ in range(1200):
  a,b,c=P[rng.choice(len(P),3,replace=False)]
  normal=np.cross(a-b,a-c);normal/=max(1e-10,np.linalg.norm(normal))
  if abs(normal@axis)<.89:continue
  hit=P[np.abs((P-a)@normal)<tol]
  if len(hit)>len(best):best=hit
 if len(best)<100:raise ValueError('floor fit too weak')
 origin=best.mean(0);normal=np.linalg.svd(best-origin,full_matrices=False)[2][-1]
 if normal@axis<0:normal=-normal
 U=ims[0].cam_from_world().matrix()[0,:3];V=np.cross(normal,U);V/=np.linalg.norm(V);U=np.cross(V,normal)
 plane=np.stack([U,V,origin],axis=1)
 def transform(im):
  R=im.cam_from_world().matrix()
  T=R[:,:3]@plane;T[:,2]+=R[:,3]
  return im.camera.calibration_matrix()@T
 def project(H,x):
  y=H@np.r_[x,1];return y[:2]/y[2]
 corners=np.array([project(np.linalg.inv(transform(i)),[x,y]) for i in ims for x in [0,i.camera.width] for y in [0,i.camera.height]])
 lo=corners.min(0);hi=corners.max(0);scale=1600/max(hi-lo);w,h=np.ceil((hi-lo)*scale).astype(int)
 A=np.array([[scale,0,-scale*lo[0]],[0,scale,-scale*lo[1]],[0,0,1]])
 mosaic=np.zeros((h,w,3));weights=np.zeros((h,w))
 traces=[];hits=[];quads=[];regions={}
 for im in ims:
  n=int(Path(im.name).stem);f=cv.imread(str(d/'frames'/im.name))
  K=im.camera.calibration_matrix();D=np.array([im.camera.params[3],0,0,0,0])
  H=A@np.linalg.inv(transform(im))
  def xy(x,y):
   pt=cv.undistortPoints(np.float64([[[x,y]]]),K,D,P=K)[0,0]
   return project(H,pt).round(2).tolist()
  traces.append([n,*xy(*K[:2,2])])
  for b in obs[n]['scene']:
   if b['class']=='quadcopter':
    x,y,l,t=b['bbox']
    quads.append([n,*xy((x+l)/2,(y+t)/2)])
  for b in obs[n]['accepted']:
   x,y,l,t=b['bbox'];hit=[n,b['class'],b['conf'],*xy((x+l)/2,(y+t)/2)]
   hits.append(hit);regions[tuple(hit)]=[x/f.shape[1],y/f.shape[0],l/f.shape[1],t/f.shape[0]]
  fh,fw=f.shape[:2]
  yy,xx=np.ogrid[-1:1:fh*1j,-1:1:fw*1j]
  wt=np.maximum(0,(1-xx**2)*(1-yy**2))**3
  warped=cv.warpPerspective(cv.undistort(f,K,D),H,(w,h))
  weight=cv.warpPerspective(wt,H,(w,h))*np.any(warped,axis=2)
  mosaic+=warped*weight[:,:,None];weights+=weight
 mosaic/=np.maximum(weights[:,:,None],1e-8);mosaic[weights<.002]=[37,41,16]
 cv.imwrite(str(dest/'floor.jpg'),mosaic.astype('uint8'))
 groups=[]
 for n,label,score,x,y in sorted(hits,key=lambda a:-a[2]):
  group=next((g for g in groups if g['label']==label and np.hypot(g['x']-x,g['y']-y)<.032*max(w,h)),None)
  if group is None:
   group=dict(label=label,x=x,y=y,frames=[],regions={},positions=[],score=score);groups.append(group)
  if n not in group['frames']:group['frames'].append(n);group['positions'].append([x,y]);group['regions'][n]=regions[(n,label,score,x,y)]
 for group in groups:
  group['x'],group['y']=np.median(group.pop('positions'),axis=0).round(2).tolist()
  group['quad_frames']=sorted(set(n for n,x,y in quads if np.hypot(group['x']-x,group['y']-y)<.036*max(w,h)))
 result=dict(quads=quads,w=int(w),h=int(h),trace=traces,groups=[g for g in groups if len(g['frames'])>=3],plane_support=len(best),hits=hits)
 (dest/'floor.json').write_text(json.dumps(result,indent=2))
 print(len(best),w,h,len(hits),[(g['label'],len(g['frames'])) for g in result['groups']])
 return result
if __name__=='__main__':make(Path('.'),Path('.'))
