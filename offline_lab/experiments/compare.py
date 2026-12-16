import sys
sys.path.insert(0,'..')
from score import *
from consensus import fuse,restore
import cv2
d=json.load(open('results.json'))
score(d)
for k,z in d.items():
 shape=cv2.imread('data/images/val/'+k).shape
 a,r,s=fuse(z['base'],z['review'],z['scene'],z['aug'],shape)
 for v in a[len(z['base']):]:print(k,v)
 z['base']=a
score(d)
