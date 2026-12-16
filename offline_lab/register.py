import pycolmap as pc,cv2 as cv,numpy as np,json
from pathlib import Path
def align(root):
 r=max((pc.Reconstruction(x) for x in (root/'opt/models').iterdir() if x.is_dir()),key=lambda x:x.num_reg_images())
 cv.setNumThreads(3);cv.setRNGSeed(21)
 sift=cv.SIFT_create(nfeatures=2200)
 desc=[];xyz=[]
 for im in sorted(r.images.values(),key=lambda x:x.name):
  f=cv.imread(str(root/'opt/frames'/im.name),0)
  pts=[p for p in im.points2D if p.has_point3D() and r.points3D[p.point3D_id].track.length()>=3 and r.points3D[p.point3D_id].error<1.6]
  if not pts:continue
  k,d=sift.detectAndCompute(f,None)
  if d is None:continue
  matches=cv.BFMatcher().match(np.float32([q.pt for q in k]),np.float32([q.xy for q in pts]))
  for m in matches:
   if m.distance<2:
    desc.append(d[m.queryIdx]);xyz.append(r.points3D[pts[m.trainIdx].point3D_id].xyz)
 xyz=np.array(xyz)
 print(len(desc),flush=True)
 matcher=cv.FlannBasedMatcher(dict(algorithm=1,trees=5),dict(checks=64));matcher.add([np.float32(desc)]);matcher.train()
 out={}
 for folder in sorted((root/'main/models').iterdir()):
  model=pc.Reconstruction(folder)
  if model.num_reg_images()<6 or next(iter(model.cameras.values())).model_name!='SIMPLE_RADIAL':continue
  for im in sorted(model.images.values(),key=lambda x:x.name):
   f=cv.imread(str(root/'main/frames'/im.name),0)
   k,d=sift.detectAndCompute(f,None)
   if d is None:continue
   pairs={}
   for a,b in matcher.knnMatch(d,k=2):
    if a.distance<.8*b.distance:pairs[tuple(xyz[a.trainIdx])]=k[a.queryIdx].pt
   if len(pairs)<12:continue
   X=np.array(list(pairs.keys()));u=np.array(list(pairs.values()))
   K=im.camera.calibration_matrix();D=np.array([im.camera.params[3],0,0,0,0])
   ok,w,t,ids=cv.solvePnPRansac(X,u,K,D,iterationsCount=1200,reprojectionError=4,flags=cv.SOLVEPNP_EPNP)
   if not ok or len(ids)<12:continue
   ids=ids.flatten()
   if cv.contourArea(cv.convexHull(np.float32(u[ids])))<.05*f.size:continue
   w,t=cv.solvePnPRefineLM(X[ids],u[ids],K,D,w,t)
   R=cv.Rodrigues(w)[0]
   err=np.linalg.norm(cv.projectPoints(X[ids],w,t,K,D)[0][:,0]-u[ids],axis=1)
   if np.median(err)>2 or np.min((X[ids]@R.T+t.T)[:,2])<=0:continue
   out[im.name]=[len(ids),float(np.median(err)),(-R.T@t).flatten().tolist()]
 print(len(out),list(out)[:6])
 (root/'cross.json').write_text(json.dumps(out))
if __name__=='__main__':
 import sys
 align(Path(sys.argv[1] if len(sys.argv)>1 else '.'))
