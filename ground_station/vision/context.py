"""Non-litter overlays for visual review. Never exported as litter or flight inputs."""
from pathlib import Path
import cv2 as cv
import numpy as np
from ultralytics import YOLO
ROOT=Path(__file__).resolve().parents[2]/'AICode'
NAMES={'quadcopter':'Дрон','tape':'Разметка'}
NAMES.update(dict(zip(
    'person|bicycle|car|motorcycle|airplane|bus|train|truck|boat|traffic light|fire hydrant|stop sign|parking meter|bench|bird|cat|dog|horse|sheep|cow|elephant|bear|zebra|giraffe|backpack|umbrella|handbag|tie|suitcase|frisbee|skis|snowboard|sports ball|kite|baseball bat|baseball glove|skateboard|surfboard|tennis racket|bottle|wine glass|cup|fork|knife|spoon|bowl|banana|apple|sandwich|orange|broccoli|carrot|hot dog|pizza|donut|cake|chair|couch|potted plant|bed|dining table|toilet|tv|laptop|mouse|remote|keyboard|cell phone|microwave|oven|toaster|sink|refrigerator|book|clock|vase|scissors|teddy bear|hair drier|toothbrush'.split('|'),
    'Человек|Велосипед|Автомобиль|Мотоцикл|Самолёт|Автобус|Поезд|Грузовик|Лодка|Светофор|Гидрант|Стоп|Паркомат|Скамья|Птица|Кошка|Собака|Лошадь|Овца|Корова|Слон|Медведь|Зебра|Жираф|Рюкзак|Зонт|Сумка|Галстук|Чемодан|Фрисби|Лыжи|Сноуборд|Мяч|Воздушный змей|Бита|Перчатка|Скейтборд|Доска|Ракетка|Бутылка|Бокал|Чашка|Вилка|Нож|Ложка|Миска|Банан|Яблоко|Сэндвич|Апельсин|Брокколи|Морковь|Хот-дог|Пицца|Пончик|Торт|Стул|Диван|Растение|Кровать|Стол|Унитаз|Экран|Ноутбук|Мышь|Пульт|Клавиатура|Телефон|Микроволновка|Духовка|Тостер|Раковина|Холодильник|Книга|Часы|Ваза|Ножницы|Игрушка|Фен|Зубная щётка'.split('|'),strict=True)))

def stripes(frame):
    h,w=frame.shape[:2]
    k=min(1.,800/w)
    small=cv.resize(frame,None,fx=k,fy=k,interpolation=cv.INTER_AREA) if k<1 else frame
    gray=cv.cvtColor(small,cv.COLOR_BGR2GRAY)
    gray=cv.GaussianBlur(gray,(3,3),0)
    base=float(np.median(gray[::8,::8]))
    _,mask=cv.threshold(gray,min(221,max(145,base+31)),255,cv.THRESH_BINARY)
    mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((3,3),np.uint8))
    found=[]
    for cnt in cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
        rect=cv.minAreaRect(cnt)
        width,length=sorted(rect[1])
        if width<4 or length<small.shape[1]*.065 or length<width*3.1 or width>small.shape[1]*.10:continue
        if cv.contourArea(cnt)<.72*width*length:continue
        shape=np.rint(cv.boxPoints(rect)/k).astype(np.int32)
        shape[:,0]=np.clip(shape[:,0],0,w-1)
        shape[:,1]=np.clip(shape[:,1],0,h-1)
        x,y,a,b=cv.boundingRect(shape)
        found.append({'class':'tape','source':'geometry','polygon':shape.tolist(),'bbox':[x,y,x+a,y+b]})
    return found

class Context:
    def __init__(self,device):
        self.device=device
        self.models={}

    def detect(self,frame,forward):
        rows=self._pass(frame,forward)
        if not forward:
            # General scene classes must be available in nadir imagery as well.
            for obj in self._pass(frame,True,compact=True):
                if obj['class'] in ('airplane','kite'):continue
                if obj['conf']<.52 or obstructs(obj,rows):continue
                rows.append(obj)
        return rows

    def _pass(self,frame,forward,compact=False):
        name='yolo26n.pt' if forward else 'quad.pt'
        path=ROOT/name
        if forward and not compact and self.device.startswith('cuda') and (ROOT.parent/'yolo26x.pt').is_file():path=ROOT.parent/'yolo26x.pt'
        name=path.name
        if not path.is_file():raise FileNotFoundError(path)
        if name not in self.models:self.models[name]=YOLO(str(path),task='detect')
        result=self.models[name].predict(frame,device=self.device,imgsz=640 if compact else 800,
              conf=.38 if forward else .35,max_det=24,verbose=False)[0]
        rows=[] if forward else stripes(frame)
        for x,y,r,b,score,idx in result.boxes.data.cpu().tolist():
            label=result.names[int(idx)]
            if label=='quadcopter':
                # Cropped containers at the image boundary often resemble rotor guards.
                h,w=frame.shape[:2]
                clipped=min(x,y,w-r,h-b)<3
                if score < (.71 if clipped else .54):continue
            rows.append({'class':label,'source':'scene','bbox':[int(x),int(y),int(r),int(b)],'conf':float(score)})
        return rows

def obstructs(box,scene):
    # Only suppress detections centred inside a marked strip or an observed quad.
    x,y,r,b=box['bbox']
    u,v=(x+r)/2,(y+b)/2
    for item in scene:
        if item['class']=='tape':
            if cv.pointPolygonTest(np.array(item['polygon'],np.int32),(u,v),False)>=0:return True
        elif item['class']=='quadcopter':
            l,t,a,h=item['bbox']
            if l<=u<=a and t<=v<=h:return True
    return False

def draw_scene(frame,objects,russian=False):
    """Thin corner markers. Name repeated objects once to keep the picture legible."""
    from PIL import Image,ImageDraw,ImageFont
    canvas=frame.copy()
    h,w=canvas.shape[:2]
    tagged=set()
    tags=[]
    for item in objects:
        label=item['class']
        x,y,r,b=item['bbox']
        if label=='tape':
            cv.polylines(canvas,[np.array(item['polygon'],np.int32)],True,(230,205,100),2,cv.LINE_AA)
        else:
            size=max(3,min(15,(r-x)//4,(b-y)//4))
            for u,dx in ((x,size),(r,-size)):
                for v,dy in ((y,size),(b,-size)):
                    cv.polylines(canvas,[np.array([[u+dx,v],[u,v],[u,v+dy]],np.int32)],False,(255,214,119),2,cv.LINE_AA)
        if label not in tagged or label=='quadcopter':
            tags.append((label,x,y,b))
            tagged.add(label)
    if not tags:return canvas
    pic=Image.fromarray(canvas[:,:,::-1])
    d=ImageDraw.Draw(pic)
    for path in ['/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/System/Library/Fonts/Supplemental/Arial.ttf','C:/Windows/Fonts/arial.ttf']:
        if Path(path).exists():
            font=ImageFont.truetype(path,max(15,round(w/58)))
            break
    else:
        font=ImageFont.load_default()
        russian=False
    taken=[]
    for label,x,y,b in tags:
        name=NAMES.get(label,label) if russian else label
        tw=int(d.textlength(name,font=font))+10
        th=d.textbbox((0,0),'Ag',font=font)[3]+6
        left=min(w-tw,max(0,x))
        for top in [y-th-2,b+2,y+2,y+th+4]:
            if 0<=top<=h-th and not any(abs(top-q)<th and left<a and left+tw>u for u,q,a in taken):
                taken.append((left,top,left+tw))
                d.rounded_rectangle((left,top,left+tw,top+th),4,fill='#16354b')
                d.text((left+5,top+1),name,fill='#d3eeff',font=font)
                break
    return np.asarray(pic)[:,:,::-1].copy()
