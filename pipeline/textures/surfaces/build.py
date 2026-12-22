"""Rebuilds assets/surfaces from the photos and data/. At most 3 processes.
usage (repo root): tools/venv-tex/Scripts/python.exe pipeline/textures/surfaces/build.py [synth|proof]
synth skips the photo stages (registration, marks); proof only reprojects and rewrites the index."""
import subprocess,sys,time,os
from pathlib import Path
here=Path(__file__).parent;env={**os.environ,'PYTHONUTF8':'1'}
def stage(*jobs):
    t=time.time();run=[];jobs=[j.split() for j in jobs]
    while jobs or run:
        while jobs and len(run)<3:j=jobs.pop(0);run.append((j,subprocess.Popen([sys.executable,'-W','ignore',str(here/j[0]),*j[1:]],env=env)))
        for r in run[:]:
            if r[1].poll() is not None:
                run.remove(r)
                if r[1].returncode:[q.kill() for _,q in run];sys.exit(f'falhou: {" ".join(r[0])}')
        time.sleep(.2)
    print(f'-- {time.time()-t:.0f} s',flush=True)
mode=sys.argv[1] if len(sys.argv)>1 else 'all'
if mode=='all':
    stage('register.py ref','marks.py wall 5 7 24 30 31','marks.py wall 32 33 34 35','marks.py floor 5 7 11 12 13 23 24 25','marks.py floor 26 28 30 31 32 33 34 35','marks.py ceiling 5 7 11 12 13 24 25','marks.py ceiling 26 28 30 31 38 40')
    stage('register.py 17 16','register.py 14 18 24','register.py 19','marks.py wall fuse','marks.py floor fuse','marks.py ceiling fuse')
    stage('lattice.py');stage('brick.py look')
if mode in('all','synth'):stage('brick.py','floor.py','planes.py wall','planes.py ceiling','tiles.py')
stage('proof.py brick brick 16:0,190,690,800 17:450,310,960,650','proof.py floor floor 34:100,700,960,1280 12:480,700,900,1280 7:500,500,960,1280','proof.py floor floor-with-wear 11:340,860,870,1280 25:110,870,720,1215','proof.py wall wall 34:0,250,960,900 33:0,400,960,1000','proof.py ceiling ceiling 38:0,0,960,560 25:0,0,740,430')
stage('index.py')
