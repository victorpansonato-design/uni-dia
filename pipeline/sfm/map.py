"""Split focal groups before incremental mapping (PyCOLMAP 4.2 database)."""
from reconstruct import *
import sqlite3
suffix=sys.argv[1]
local=base/(suffix+'.db')
src=sqlite3.connect(db)
dst=sqlite3.connect(local)
src.backup(dst)
src.close()
standard=[2,4,6,7,16,17,31,33,34,35,36,37]
for cam,f in [(1,509.),(2,365.),(3,902.)]:
    if cam==3:
        dst.execute('INSERT INTO cameras SELECT 3,model,width,height,params,0 FROM cameras WHERE camera_id=1')
        dst.execute('INSERT INTO rigs VALUES(3,3,0)')
    dst.execute('UPDATE cameras SET params=? WHERE camera_id=?',(np.array([f,232.,416.,0.,0.] if cam==2 else [f,480.,640.,0.,0.]).tobytes(),cam))
for num in standard:
    dst.execute('UPDATE images SET camera_id=3 WHERE name=?',(f'photo/p{num:02d}.jpg',))
dst.execute('UPDATE frame_data SET sensor_id=3 WHERE data_id IN (SELECT image_id FROM images WHERE camera_id=3)')
dst.execute('UPDATE frames SET rig_id=3 WHERE frame_id IN (SELECT frame_id FROM frame_data WHERE sensor_id=3)')
dst.commit()
dst.close()
o=p.IncrementalPipelineOptions(num_threads=3,min_model_size=3,extract_colors=False,random_seed=321)
o.mapper.init_min_num_inliers=65
o.mapper.init_min_tri_angle=8
o.mapper.abs_pose_min_num_inliers=16
o.mapper.abs_pose_min_inlier_ratio=.12
o.mapper.filter_max_reproj_error=3
o.ba_global_max_refinements=2
o.ba_global_max_num_iterations=22
o.ba_local_max_num_iterations=15
o.ba_global_frames_ratio=1.32
o.ba_global_points_ratio=1.4
o.max_num_models=6
if 'photo' in sys.argv:
    o.image_names=sorted(f.relative_to(root).as_posix() for f in (root/'photo').glob('*.jpg'))
out=base/suffix
out.mkdir(exist_ok=True)
for k,r in p.incremental_mapping(local,root,out,o).items():
    print(k,r.summary(),r.cameras)
    print(sorted(im.name for im in r.images.values() if im.has_pose))
