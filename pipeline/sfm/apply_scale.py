"""Apply .work/sfm/scale/result.json once to data/cameras.json and data/measurements.json, together."""
import json
import os
import shutil
import time
from pathlib import Path
import numpy as np

CAM, SUR = Path('data/cameras.json'), Path('data/measurements.json')
load = lambda p: json.loads(p.read_text(encoding='utf8'))
result, cameras, survey = load(Path('.work/sfm/scale/result.json')), load(CAM), load(SUR)
if survey['scale'].get('applied'):
    raise SystemExit('scale.applied already true, nothing done')
f = result['factor']
rel = (result['interval68'][1] - result['interval68'][0]) / 2 / f
OLD_REL = .10   # common scale term that deliver.py put in every sigma

def scaled(value, digits):
    return np.round(np.asarray(value, float) * f, digits).tolist()

for c in cameras:
    c['position'] = scaled(c['position'], 6)
# values and measurements hold only lengths (tilt and slope are height differences in metres)
survey['values'] = {k: scaled(v, 5) for k, v in survey['values'].items()}
for m in survey['measurements'].values():
    v, s = np.asarray(m['value'], float), np.asarray(m['sigma'], float)
    local = np.sqrt(np.maximum(s ** 2 - (OLD_REL * v) ** 2, 0))
    m['value'], m['sigma'] = scaled(v, 5), scaled(np.hypot(local, rel * v), 5)
survey['scale'] = dict(applied=True, factor=f, interval68=result['interval68'], statistical68=result['statistical68'],
    source='pipeline/sfm/scale.py, pipeline/sfm/apply_scale.py',
    note='Fator já aplicado a posições das câmeras e a todos os comprimentos deste arquivo. Não aplicar de novo. '
         'measured está na escala do ajuste antes da correção. factor = nominal / measured. residual = ln(factor do objeto / fator). '
         'sigma é a incerteza relativa atribuída, com o nominal incluído. Cada sigma de measurements combina erro local e a incerteza comum da escala.',
    objects=result['objects'], leaveOneOut=result['leaveOneOut'], previousChecks=survey['scale'].get('checks', {}))

pairs = [(CAM, cameras), (SUR, survey)]
for path, data in pairs:
    shutil.copy2(path, Path('.work/sfm') / f'before-scale-{path.name}')
    path.with_suffix('.json.tmp').write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf8')

def swap(src, dst):
    for _ in range(100):   # Windows refuses the swap while a reader holds the file
        try:
            return os.replace(src, dst)
        except PermissionError:
            time.sleep(.05)
    raise SystemExit(f'could not replace {dst}')

swap(CAM.with_suffix('.json.tmp'), CAM)
try:
    swap(SUR.with_suffix('.json.tmp'), SUR)
except SystemExit:
    shutil.copy2('.work/sfm/before-scale-cameras.json', CAM)
    raise
print('applied', f, 'relative sigma', round(rel, 4))
