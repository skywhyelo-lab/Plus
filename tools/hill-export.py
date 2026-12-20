# Холм из tools/hill.py: обрезка неба в webp, карта ветра и обои.
# python hill-export.py <папка с day.png, eve.png, sun.png, map.png> <assets/images> <assets/wallpapers>
import sys,os
import numpy as np
from PIL import Image
BASE=9/16 # кадр 16:9, ниже него в рендере трава под дымку
src,dst,walls=sys.argv[1:4]
for m in ('day','eve','sun'):
    p=f'{src}/{m}.png'
    if not os.path.exists(p): continue
    im=Image.open(p).convert('RGBA'); W,H=im.size
    t=int(W*BASE*.365); im=im.crop((0,t,W,H))
    for w in (2880,1600):
        o=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS) if w!=im.width else im
        f=f'{dst}/hill-{m}-{w}.webp'; o.save(f,quality=76 if w>2000 else 78,alpha_quality=90,method=6); print(f,o.size,os.path.getsize(f)//1024,'KB')

def wind_map(p,f):
    im=np.asarray(Image.open(p).convert('RGBA')).astype(float); W=im.shape[1]
    im=im[int(W*BASE*.365):]; al=im[...,3]/255; rg=im[...,:2]/np.maximum(al,.02)[...,None]
    # над гребнем повторяем верхнюю травинку, чтобы качалась и кромка холма
    solid=al>.6; top=np.where(solid.any(0),solid.argmax(0)+3,0); y=np.arange(im.shape[0])[:,None]
    idx=np.maximum(y,top[None,:]); rg=np.take_along_axis(rg,idx[...,None].repeat(2,2),0)
    out=np.dstack([np.clip(rg,0,255),np.zeros(al.shape)]).astype('uint8')
    Image.fromarray(out).resize((960,round(out.shape[0]*960/W)),Image.BOX).save(f,quality=72,method=6); print(f,os.path.getsize(f)//1024,'KB')
if os.path.exists(f'{src}/map.png'): wind_map(f'{src}/map.png',f'{dst}/hill-wind.webp')

dst=walls; os.makedirs(dst,exist_ok=True)
h=lambda c:np.array([int(c[i:i+2],16) for i in (1,3,5)],float)
SKY={'day':('day','#1757c2','#3f86de','#93c5f3'),'eve':('evening','#0a143e','#23407f','#5b86d0'),'sun':('sunset','#56295f','#b4575a','#ffb274')}
rng=np.random.default_rng(1)
for m,(name,a,b,c) in SKY.items():
    p=f'{src}/{m}.png'
    if not os.path.exists(p): continue
    im=np.asarray(Image.open(p).convert('RGBA'),float); W=im.shape[1]; H=int(W*BASE); im=im[:H]
    t=np.linspace(0,1,H)/.60; a,b,c=h(a),h(b),h(c)
    col=np.where((t<.52)[:,None],a+(b-a)*(t/.52)[:,None],b+(c-b)*np.clip((t-.52)/.48,0,1)[:,None])
    sky=np.repeat(col[:,None,:],W,1)+rng.uniform(-1.2,1.2,(H,W,1))
    al=im[...,3:]/255; out=np.clip(im[...,:3]*al+sky*(1-al),0,255).astype('uint8')
    f=f'{dst}/pulse-{name}.jpg'; Image.fromarray(out).save(f,quality=90,optimize=True); print(f,os.path.getsize(f)//1024,'KB')
