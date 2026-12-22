"""Match view groups in small batches. Add links to selected video frames."""
from reconstruct import *
from itertools import combinations

groups=[
 [1,2,3,5,6], [3,4,5,8,11,39],[3,5,6,7,8,9,10],[6,7,9,10,12,13,40],
 [8,10,11,12,14,39,40],[12,13,14,15,16,19],[14,15,17,18,24],[12,14,18,24,28,36,39],
 [13,16,19,29,32],[18,20,21,22],[20,21,22,23,25,30],[21,22,23,25,26,27,38],
 [22,26,30,31,35,38],[23,24,27,28,37],[25,26,28,36,37,38],[27,28,29,30],[30,31,32,33,34,35],
 [7,9,10,32,33],[23,28,30,34],[16,19,20],[11,18,26,36],[4,27,37,38],[1,2,30,31,35]]
pairs=set()
def add(x,y):
    if x!=y: pairs.add(tuple(sorted([x,y])))
def photo(k):return f'photo/p{k:02d}.jpg'
if 'photo' in sys.argv:
    for group in groups:
        for x,y in combinations(group,2):add(photo(x),photo(y))
video=sorted(f.relative_to(root).as_posix() for f in (root/'video').glob('*.jpg'))
if 'video' in sys.argv:
    for i,x in enumerate(video):
        for step in (1,2,4):
            if i>=step: add(x,video[i-step])
if 'links' in sys.argv:
    from links import links
    for k,ids in links.items():
        for i in ids: add(photo(k),video[i])
path=base/(sys.argv[1]+'-pairs.txt')
path.write_text(''.join(f'{a} {b}\n' for a,b in sorted(pairs)))
print(len(pairs))
m=p.FeatureMatchingOptions(num_threads=3)
v=p.TwoViewGeometryOptions()
v.ransac.max_error=3.
v.ransac.max_num_trials=3000
p.match_image_pairs(db,m,p.ImportedPairingOptions(block_size=16,match_list_path=path),v,p.Device.cpu)
