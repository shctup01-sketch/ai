# 화톳불과 길가 화로가 선 자리를 땅의 막힌 칸(d_*.png 빨강의 1번 비트)에 찍는다. 자리는 rpg/index.html 의 BONF.p 와 BFR.road 에서 읽는다.
# 켜기만 하므로 여러 번 돌려도 같다. 땅 그림을 다른 가지에서 받은 뒤에는 이것을 다시 돌린다.   python tools/world/bonfire_feet.py   (저장소의 맨 위 폴더에서)
import json,re,hashlib,io,math,numpy as np; from PIL import Image,ImageDraw
W='rpg/world/'; S=open('rpg/index.html',encoding='utf-8').read(); B=json.loads(re.search(r'const BONF = \{ p: (\[[^\]]*\])',S).group(1)); L=json.loads(re.search(r'road: (\[\[.*?\]\])',S).group(1))
F=json.load(open(W+'props.json',encoding='utf-8'))['props']['harben_141']['foot'][0]; C={}        # 화로는 하르벤의 다른 쇠화로와 같은 발자리
def cell(i,j): C.setdefault((i>>9,j>>9),set()).add((i&511,j&511))
i0,j0=B[0]*2,B[1]*2
for j in range(int(j0)-4,int(j0)+5):
    for i in range(int(i0)-4,int(i0)+5):
        if math.hypot((i+.5-i0)/2,(j+.5-j0)/2)<1.25: cell(i,j)                                    # 화톳불은 둘레 1.25 m
for x,z,*_ in L:
    a,b=math.floor(x*2)-4,math.floor(z*2)-4; m=Image.new('L',(10,10)); ImageDraw.Draw(m).polygon([((x+u)*2-a,(z+v)*2-b) for u,v in F],fill=1)
    for j,i in np.argwhere(np.asarray(m)>0).tolist(): cell(a+i,b+j)
P=json.load(open('rpg/world/crypt5.json',encoding='utf-8')); own={k:b[2]['n'] for k,b in P['blocks'].items() if b[2].get('n')}; done=[]
def put(f,cells,skip=None):
    a=np.array(Image.open(W+f).convert('RGB')); n=0
    for i,j in cells:
        if skip and a[j,i,1]>200: raise SystemExit(f'{f} {i},{j}: 묘지의 땅이다')
        if not a[j,i,0]&1: a[j,i,0]|=1; n+=1
    if n: Image.fromarray(a).save(W+f,optimize=True); done.append(f)
    print(f,len(cells),'칸, 새로 막은 칸',n)
for (bi,bj),c in sorted(C.items()):
    k=f'{bi}_{bj}'; put(f'd_{k}.png',c)
    if k in own: put(f'd_{own[k]}.png',c,1)
# 묘지가 놓인 땅의 도장(yard_place.test.js 가 본다): 이번에 찍은 그림이 아니어도 모두 다시 셈한다(합칠 때 그림만 따라온 블록이 있다)
M=json.load(open(W+'world.json',encoding='utf-8')); T=open('rpg/world/crypt5.json',encoding='utf-8',newline='').read(); U=T
for k in P['land']:
    if k=='zones': continue
    h=hashlib.sha1(); [h.update(open(W+f,'rb').read()) for f in(f'd_{k}.png',f'o_{k}.bin',f'x_{k}.webp',f't_{k}.webp')]; fl=M['blocks'][k][2].get('fl')
    if fl is not None: h.update(json.dumps(fl,separators=(',',':'),ensure_ascii=False).encode())
    assert U.count(f'"{k}":"{P["land"][k]}"')==1 or U.count(f'"{k}": "{P["land"][k]}"')==1; U=U.replace(P['land'][k],h.hexdigest()[:12])
if U!=T: [open(f,'w',encoding='utf-8',newline='').write(U) for f in('rpg/world/crypt5.json','server/shared/crypt5.json')]; print('도장을 다시 찍었다')
