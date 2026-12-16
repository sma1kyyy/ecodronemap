"""Build a self-contained, read-only viewer from local COLMAP and YOLO results."""
import json,sys,base64,cv2,pycolmap as pc,numpy as np
from pathlib import Path
from candidates import bottle_hints
src,dest=map(Path,sys.argv[1:3])
dest.mkdir(exist_ok=True,parents=True)
models=[]
coverage={}
for key in (sys.argv[3:] or ['opt','main']):
 d=src/key
 meta=json.loads((d/'trajectory.json').read_text())
 obs={a['frame']:a for a in json.loads((d/'observations.json').read_text())}
 used=set()
 for path in sorted((d/'models').iterdir()):
  if not path.is_dir():continue
  r=pc.Reconstruction(path)
  if r.num_reg_images()<6:continue
  points=[];index={}
  for idx,p in r.points3D.items():
   if p.track.length()>=3 and p.error<=2 and np.isfinite(p.xyz).all():
    index[idx]=len(points)
    points.append([*np.round(p.xyz,5).tolist(),*(int(x) for x in p.color)])
  if not points:continue
  frames=[]
  for im in sorted(r.images.values(),key=lambda i:i.name):
   if not im.has_pose:continue
   n=int(Path(im.name).stem)
   used.add(n)
   f=cv2.imread(str(d/'frames'/im.name))
   h,w=f.shape[:2]
   small=cv2.resize(f,(640,round(h*640/w)),interpolation=cv2.INTER_AREA)
   jpg=base64.b64encode(cv2.imencode('.jpg',small,[1,80])[1]).decode()
   seen=[index[x.point3D_id] for x in im.points2D if x.has_point3D() and x.point3D_id in index]
   boxes=[]
   obs[n]['review'].extend(bottle_hints(obs[n].get('scene', [])))
   for cat in ['accepted','review']:
    for b in obs[n][cat]:
     boxes.append(['extra' if cat=='accepted' and b.get('source')=='rotation' else cat,b['class'],round(100*b['conf']),*np.round(np.array(b['bbox'])/[w,h,w,h],5).tolist()])
   frames.append(dict(n=n,t=round(n/meta['fps'],3),pos=im.projection_center().tolist(),seen=seen,boxes=boxes,img=jpg))
  name=key+'-'+path.name
  r.export_PLY(dest/(name+'.ply'))
  models.append(dict(name=name,key=key,step=max(1,round(meta['fps']/3)),points=points,frames=frames,raw=r.num_points3D(),error=round(r.compute_mean_reprojection_error(),3)))
 coverage[key]=dict(registered=len(used),sampled=len(obs),missing=sorted(set(obs)-used))
if not models:raise RuntimeError('No component with 6 or more registered images')
models.sort(key=lambda m:(m['key']!='opt',m['frames'][0]['n']))
extra={}
if any(m['key']=='opt' for m in models):
 from floor import make
 extra=make(src,dest)
 extra['name']=max((m for m in models if m['key']=='opt'),key=lambda m:len(m['frames']))['name']
 import hashlib
 extra['id']=hashlib.sha256((dest/'floor.jpg').read_bytes()+(dest/'floor.json').read_bytes()).hexdigest()[:16]
 zone=src/'survey-zone.json'
 if zone.exists():
  cfg=json.loads(zone.read_text())
  if cfg.get('id')==extra['id']:extra['zone']=cfg['zone']
 extra['jpg']=base64.b64encode((dest/'floor.jpg').read_bytes()).decode()
 if (src/'cross.json').exists():
  match=json.loads((src/'cross.json').read_text())
  extra['links']={int(Path(k).stem):v for k,v in match.items()}
  (dest/'cross.json').write_text(json.dumps(match,indent=2))
record = src/'flight.json'
extra['flight'] = json.loads(record.read_text()) if record.exists() else {}
data=json.dumps(models,separators=(',',':'),allow_nan=False).replace('</','<\\/')
template=Path(__file__).with_name('viewer.html').read_text()
(dest/'Replay.html').write_text(template.replace('/*DATA*/',data).replace('/*FLOOR*/',json.dumps(extra,allow_nan=False).replace('</',r'<\/')))
for m in models:
 del m['points']
 for f in m['frames']:
  del f['img'],f['seen']
(dest/'report.json').write_text(json.dumps(dict(scale='unknown',flight=extra['flight'],coverage=coverage,models=models),indent=2))
print(coverage)
