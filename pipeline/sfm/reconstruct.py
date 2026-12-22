"""Run from the repository root with the local sfm environment."""
import os
for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
import shutil, sys
import pycolmap as p
import cv2
import numpy as np
cv2.setNumThreads(2)
base=Path('.work/sfm')
root=base/'images'
db=base/'room.db'

def extract():
    for folder in ('photo','video'):
        target=root/folder
        target.mkdir(parents=True,exist_ok=True)
        if folder=='photo':
            for file in Path('reference/photos').glob('*.jpg'):
                shutil.copyfile(file,target/file.name)
        else:
            cap=cv2.VideoCapture('reference/video.mp4',cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
            assert cap.isOpened()
            best=-1
            for i in range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))):
                ok,im=cap.read()
                if not ok: break
                if i%3==0:
                    sharp=cv2.Laplacian(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),cv2.CV_32F).var()
                    if sharp>best:
                        best,frame,idx=sharp,im,i
                if i%24==23:
                    cv2.imwrite(str(target/f'v{idx:04d}.jpg'),frame,[cv2.IMWRITE_JPEG_QUALITY,97])
                    best=-1
            cap.release()
        opts=p.FeatureExtractionOptions(num_threads=3)
        opts.sift.max_num_features=3500 if folder=='photo' else 1800
        p.extract_features(db,root,sorted(f.relative_to(root).as_posix() for f in target.glob('*.jpg')),
            camera_mode=p.CameraMode.SINGLE,reader_options=p.ImageReaderOptions(camera_model='RADIAL',
            default_focal_length_factor=.48 if folder=='photo' else .8),extraction_options=opts,device=p.Device.cpu)

if __name__=='__main__':
    if 'extract' in sys.argv: extract()
