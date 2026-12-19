# pack one rendered character (c2out/raw) into the game: rpg/chars/<id>/0..5.webp (192px pixel pass) + port.webp; prints walk drift
import sys,os,json; sys.path.insert(0,'.')
from pix2 import pixelate
from stylematch import restyle   # match the knight's pixel strength (contrast + fine detail), keeping the model's own colours
from PIL import Image
C=256; out=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../rpg/chars')
SRC={0:('a',0,12),1:('w',0,16),2:('a',1,12),3:('a',2,12),4:('h',0,8),5:('h',1,8)}
for c in sys.argv[1:]:
    os.makedirs(f'{out}/{c}',exist_ok=True)
    for r,(t,row,n) in SRC.items():
        sh=Image.new('RGBA',(n*C,8*C),(0,0,0,0))
        for d in range(8):
            a=Image.open(f'c2out/raw/{c}_{t}_{d}.png'); sh.paste(a.crop((0,row*C,n*C,row*C+C)),(0,d*C))
        pixelate(sh,cell=192,colors=160,edge=0.1,sharp=30).save(f'{out}/{c}/{r}.webp',quality=90,alpha_quality=90,method=6)
    restyle([f'{out}/{c}/{r}.webp' for r in range(6)])
    if os.path.exists(f'c2out/port_{c}.png'): Image.open(f'c2out/port_{c}.png').save(f'{out}/{c}/port.webp',quality=88)
    print(c, json.dumps([json.loads(open(f'c2out/raw/{c}_drift_{d}.txt').read().strip().splitlines()[-1])['drift'] for d in range(8)]))
