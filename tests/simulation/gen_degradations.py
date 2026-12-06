"""Make simulated bad captures (defocus, saturated back-light with bloom, under-exposure, noise) from sharp photos.

See docs/QUALITY_TESTING.md. Run with a Python that has numpy and Pillow.
"""
import numpy as np, os, json
from PIL import Image, ImageFilter
import sys
# usage: gen_degradations.py <dir with sharp photos> <output dir> name1 name2 ...   (names without .jpg)
S=sys.argv[1].rstrip('/')+'/'; O=sys.argv[2].rstrip('/')+'/'
bases=sys.argv[3:]
os.makedirs(O,exist_ok=True)
def load(n):
    im=Image.open(S+n+'.jpg').convert('L'); h=int(im.height*1600/im.width); return im.resize((1600,h),Image.LANCZOS)
def blur(im,s): return im.filter(ImageFilter.GaussianBlur(s)) if s else im
def bloom(im,k):
    a=np.asarray(im,float)/255*k
    over=np.clip(a-1,0,None)
    g=np.asarray(Image.fromarray((np.clip(over,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(25)),float)/255
    return Image.fromarray((np.clip(a+0.6*g*k,0,1)*255).astype('uint8'))
def dark(im,f,noise):
    a=np.asarray(im,float)*f
    rng=np.random.default_rng(1); a=a+rng.normal(0,noise,a.shape)
    return Image.fromarray(np.clip(a,0,255).astype('uint8'))
meta={}
for n in bases:
    b=load(n)
    var={'orig':b}
    for s in (1.5,3,5,8,12): var[f'blur{s}']=blur(b,s)
    for k in (1.5,2.5,4): var[f'bloom{k}']=bloom(b,k)
    var['dark0.25']=dark(b,0.25,3); var['dark0.12']=dark(b,0.12,3)
    var['noise12']=dark(b,1.0,12); var['noise25']=dark(b,1.0,25)
    for v,im in var.items():
        im.convert('RGB').save(f'{O}{n}__{v}.jpg',quality=95)
print(len(os.listdir(O)))
