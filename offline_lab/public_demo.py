"""Generate a reduced public viewer for the reviewed Atlas 4 flight only."""
import base64, json, sys
from pathlib import Path
import cv2 as cv
import numpy as np

def unpack(s, key):
    return json.JSONDecoder().raw_decode(s.split('const '+key+'=',1)[1])[0]

def decode(jpg):
    return cv.imdecode(np.frombuffer(base64.b64decode(jpg), np.uint8),1)

def encode(pic):
    return base64.b64encode(cv.imencode('.jpg',pic,[1,85])[1]).decode()

def main():
    source,target=map(Path,sys.argv[1:3])
    s=source.read_text()
    floor=unpack(s,'floor')
    known=json.loads(Path(__file__).with_name('survey-zone.json').read_text())
    if floor.get('id')!=known['id'] or floor['zone']!=known['zone']:
        raise ValueError('This export requires the reviewed demo flight')
    model=next(m for m in unpack(s,'data') if m['name']==floor['name'])
    photo=decode(floor['jpg'])
    photo[:,:round(.314*photo.shape[1])]=(37,41,16)
    floor['jpg']=encode(photo)
    floor.pop('links',None)
    for f in model['frames']:
        image=decode(f['img'])
        masked=np.full_like(image,(37,41,16))
        h,w=image.shape[:2]
        for group in floor['groups']:
            box=group['regions'].get(str(f['n']))
            if not box:continue
            x,y,r,b=np.rint(np.array(box)*[w,h,w,h]).astype(int)
            left,top=max(0,x-16),max(0,y-16)
            masked[top:b+16,left:r+16]=image[top:b+16,left:r+16]
        f['img']=encode(masked)
    html=Path(__file__).with_name('viewer.html').read_text()
    html=html.replace('<header>EcoDroneMap','<header><a href="/" style="color:inherit">← EcoDroneMap</a>').replace('Архив · без подключения к борту','Atlas 4 · нижняя камера')
    html=html.replace('<p id="stats">','<p>Показаны фрагменты с находками. Остальная часть кадра скрыта. Нажмите номер на карте для проверки.</p><p id="stats">')
    target.write_text(html.replace('/*DATA*/',json.dumps([model],separators=(',',':'))).replace('/*FLOOR*/',json.dumps(floor)))
if __name__=='__main__':main()
