"""Offline video reconstruction. Coordinates have no metric scale."""
import sys,json
from pathlib import Path
import cv2,pycolmap as c,numpy as np
video,out=map(Path,sys.argv[1:3])
cap=cv2.VideoCapture(str(video))
if not cap.isOpened():raise ValueError(video)
images=out/'frames';images.mkdir(parents=True,exist_ok=False)
db=out/'pairs.db';models=out/'models';models.mkdir()
fps=cap.get(5);n=0
while cap.grab():
    if n%max(1,round(fps/3))==0:
        ok,f=cap.retrieve()
        if ok:cv2.imwrite(str(images/f'{n:06}.jpg'),f)
    n+=1
cap.release()
e=c.FeatureExtractionOptions();e.num_threads=4;e.sift.max_num_features=2600
m=c.FeatureMatchingOptions();m.num_threads=4
p=c.SequentialPairingOptions();p.overlap=7
c.extract_features(db,images,camera_mode=c.CameraMode.SINGLE,extraction_options=e,device=c.Device.cpu)
c.match_sequential(db,matching_options=m,pairing_options=p,device=c.Device.cpu)
o=c.IncrementalPipelineOptions();o.num_threads=4;o.min_model_size=6
maps=c.incremental_mapping(db,images,models,options=o)
if not maps:raise RuntimeError('No stable reconstruction')
r=max(maps.values(),key=lambda x:x.num_reg_images())
r.export_PLY(out/'cloud.ply')
poses={int(Path(im.name).stem):im.projection_center().tolist() for im in r.images.values() if im.has_pose}
result=dict(scale='unknown',fps=fps,frames=n,sampled=len(list(images.glob('*.jpg'))),registered=len(poses),components=len(maps),points=r.num_points3D(),error_px=r.compute_mean_reprojection_error(),poses=dict(sorted(poses.items())))
(out/'trajectory.json').write_text(json.dumps(result,indent=2))
print({k:v for k,v in result.items() if k!='poses'})
