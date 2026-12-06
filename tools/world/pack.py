# python3 pack.py <forge dir> <rpg/world dir> — trims the forge renders, halves them (2x supersample), bakes soft shadows and packs
# everything into atlas pages (WebP) + props.json. Pages are grouped by climate so a territory only loads what it shows.
import sys,json,os,re
from PIL import Image,ImageFilter
import numpy as np
from pixel import pixelize, BAY as BAY4
src,dst=sys.argv[1:3]; os.makedirs(dst,exist_ok=True)
M=json.load(open(src+'/meta.json'))
GROUPS=[('dungeon',r'^(wall_(crypt|dungeon|tower|icew|sandw)|bars_|stairs_|pillar|chest|treasure|stalagmite|sarcoph|.*_cave_)'),
 ('ash',r'(_ash|_grey_|^tomb|^mausoleum|^coffin|^ironfence|^dead_\d|_orc|^totem|^barricade)'),
 ('mist',r'(_mist|willow|swamp|^reed|^lily|crystal|turtle|lighthouse|misttower|stilthut|house_lake|boat|shipwreck|_moss|^pier)'),
 ('sand',r'(_red|_sand|_dry|cactus|palm|mesa|obelisk|_salt|_ice|_snow|_frost|snowdrift|giantbones|royal|castles)'),
 ('dark',r'(_dark|blood|burnt|thorns|cocoon|_volc|_lava|_obsid|basalt|vent|eggs|dragonbones|witch|cauldron|cage|citadel|keep_black|shroom_glow|_ash_)'),
 ('temp',r'.')]
def group(n):
    for g,rx in GROUPS:
        if re.search(rx,n): return g
def grade(n,im):   # colour corrections for renders that sit too loud on the ground: lush ferns, the bare cut ends of logs and stumps
    if not re.match(r'fern_(\d|swamp)',n): return im
    a=np.array(im).astype(np.float32); c=a[...,:3]; mx=c.max(2); mn=c.min(2); sat=(mx-mn)/np.maximum(mx,1)
    if n.startswith('fern'):
        g=c.mean(2,keepdims=True); c=g+(c-g)*0.62; c*=np.array([0.80,0.74,0.66])
    else:
        w=np.clip((mx-120)/50,0,1)*np.clip((0.34-sat)/0.12,0,1); yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]]; gr=((np.sin(xx*1.9+yy*0.7)*np.sin(yy*2.3-xx*0.4))*0.5+0.5)*0.16+0.84
        tgt=mx[...,None]/255*np.array([168,128,84.0])*gr[...,None]; c=c*(1-w[...,None])+tgt*w[...,None]
    a[...,:3]=np.clip(c,0,255); return Image.fromarray(a.astype(np.uint8),'RGBA')
items=[]
for n,m in sorted(M.items()):
    im=Image.open(f'{src}/{n}.png').convert('RGBA'); im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.LANCZOS)
    a=np.array(im)[:,:,3]; ys,xs=np.where(a>8)
    if len(xs)==0: continue
    x0,x1,y0,y1=int(xs.min()),int(xs.max())+1,int(ys.min()),int(ys.max())+1; im=im.crop((x0,y0,x1,y1))
    im=grade(n,im)
    im=pixelize(im,soft=bool(m.get('flat')),detail=1.2 if re.match(r'(boulder|stone_|outcrop|crag|cliff|mesa|basalt|spire|snowdrift|stalagmite|cavegate|minegate|pebbles|vent|obelisk|tomb|sarcoph|coffin|giantbones|dragonbones|turtleshell)',n) else 0.6 if m['cls'] in ('rock','wall','bld','stone','crag','cliff','gate','portal') else 0.3)
    it=dict(n=n,g=group(n),im=im,ox=m['x0']+x0,oy=m['y0']+y0,m=m)
    sp=f'{src}/{n}_s.png'
    if 's' in m and os.path.exists(sp):
        s=Image.open(sp).convert('RGBA').split()[3]; s=s.filter(ImageFilter.GaussianBlur(1.2)); s=s.resize((max(1,s.width//2),max(1,s.height//2)),Image.LANCZOS)
        sa=np.array(s); ys,xs=np.where(sa>6)
        if len(xs):
            x0,x1,y0,y1=int(xs.min()),int(xs.max())+1,int(ys.min()),int(ys.max())+1; s=s.crop((x0,y0,x1,y1))
            sa=np.array(s,np.float32)/255; yy,xx=np.mgrid[0:sa.shape[0],0:sa.shape[1]]; hard=((sa+BAY4[yy%4,xx%4]*0.22)>0.34)*108.0   # a flat, hard-edged shadow with a dithered fringe, as drawn by hand
            si=Image.new('RGBA',s.size,(8,10,6,0)); si.putalpha(Image.fromarray(hard.astype(np.uint8))); it['sim']=si; it['sox']=m['s'][0]+x0*2; it['soy']=m['s'][1]+y0*2
    items.append(it)
PW=2048; pages=[]; props={}
def packgroup(rects):   # rects: (h,w,key,img); shelf packing, tallest first
    rects.sort(key=lambda r:(-r[0],-r[1])); out=[]; cur=None
    def newpage():
        p=dict(im=Image.new('RGBA',(PW,PW),(0,0,0,0)),x=0,y=0,rh=0); pages.append(p); return p
    cur=newpage()
    for h,w,key,img in rects:
        if w+2>PW or h+2>PW: raise SystemExit(f'too big {key} {w}x{h}')
        if cur['x']+w+2>PW: cur['x']=0; cur['y']+=cur['rh']+2; cur['rh']=0
        if cur['y']+h+2>PW: cur=newpage()
        cur['im'].paste(img,(cur['x']+1,cur['y']+1)); out.append((key,len(pages)-1,cur['x']+1,cur['y']+1,w,h)); cur['x']+=w+2; cur['rh']=max(cur['rh'],h)
    return out
pos={}
for g,_ in GROUPS:
    rects=[]
    for it in items:
        if it['g']!=g: continue
        rects.append((it['im'].height,it['im'].width,(it['n'],'b'),it['im']))
        if 'sim' in it: rects.append((it['sim'].height,it['sim'].width,(it['n'],'s'),it['sim']))
    if rects:
        for key,p,x,y,w,h in packgroup(rects): pos[key]=(p,x,y,w,h)
for it in items:
    m=it['m']; p,x,y,w,h=pos[(it['n'],'b')]
    o=dict(b=m['base'],c=m['cls'],s=[p,x,y,w,h,round(it['ox'],1),round(it['oy'],1)],t=m['top'])
    if (it['n'],'s') in pos: p,x,y,w,h=pos[(it['n'],'s')]; o['sh']=[p,x,y,w,h,round(it['sox'],1),round(it['soy'],1)]
    for k in ('rad','poly','glow','flat'):
        if k in m: o[k]=m[k]
    props[it['n']]=o
tot=0
for i,p in enumerate(pages):
    im=p['im']; hh=p['y']+p['rh']+2; im=im.crop((0,0,PW,min(PW,hh))); f=f'{dst}/p{i}.webp'; im.save(f,'WEBP',quality=88,alpha_quality=92,method=6); tot+=os.path.getsize(f)
json.dump(dict(pages=len(pages),ppm=39.6,props=props),open(dst+'/props.json','w'),separators=(',',':'))
print(len(items),'props',len(pages),'pages',round(tot/1e6,2),'MB', {g:sum(1 for it in items if it['g']==g) for g,_ in GROUPS})
