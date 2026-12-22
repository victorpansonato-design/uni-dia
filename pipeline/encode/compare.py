from pathlib import Path
import sys
import json
import numpy as np
import OpenEXR
from PIL import Image

root = Path(sys.argv[1])
def exr(name):
    return OpenEXR.File(str(root / (name+'.exr'))).channels()['RGB'].pixels.astype(np.float32)

def y(rgb):
    return rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)

def display(rgb):
    rgb = rgb.clip(0, 1)
    return Image.fromarray(np.rint(255*np.where(rgb <= .0031308, 12.92*rgb, 1.055*rgb**(1/2.4)-.055)).astype('uint8'))

def pair(a,b,name):
    display(np.concatenate([a,b], axis=1)).save(root/(name+'.png'))

# Interior rectangles in the fixture's 640x400 camera, top-left pixel origin.
rectangles = dict(card=(295,180,345,220), orange=(202,128,255,260),
                  white=(505,126,603,266), floor=(246,331,394,384),
                  ceiling=(263,18,377,68))
channels = {key: channel for part in OpenEXR.File(str(root/'cycles.exr')).parts
            for key, channel in part.channels.items()}
def layer(name):
    return channels['ViewLayer.'+name].pixels[...,:3]

combined = layer("Combined")
glossy = (layer("Glossy Direct")+layer("Glossy Indirect"))*layer("Glossy Color")
ref = combined-glossy
display(combined).save(root/'combined.png')
h,w,_=ref.shape
results={}
for tier in ['high','low']:
    rgb=np.fromfile(root/(tier+'.rgba'),'<f4').reshape(h,w,4)[::-1,:,:3]
    pair(ref,rgb,tier)
    pair(rgb, np.abs(ref-rgb)*5, tier+'-error')
    results[tier]={}
    for key,(x0,y0,x1,y1) in rectangles.items():
        a,b=[float(y(img[y0:y1,x0:x1]).mean()) for img in (ref,rgb)]
        delta=100*(b/a-1)
        print(f'{tier:4} {key:9} {a:.6f} {b:.6f} {delta:+.3f}%')
        results[tier][key]=[a,b,delta]
mask=np.load(root/'shell.mask.npy')
pair(exr('shell')*mask[...,None], exr('shell.clean'), 'atlas')
display(exr('probe')).save(root/'probe.png')
if (root/'CPU.exr').exists() and (root/'ONEAPI.exr').exists():
    pair(exr('CPU'),exr('ONEAPI'),'devices')
(root/'metrics.json').write_text(json.dumps(results,indent=2))
if not all(abs(r[2])<=5 for res in results.values() for r in res.values()):
    raise ValueError("Luminance mismatch")
