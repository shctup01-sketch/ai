# 구도 장면의 물건 바닥 모양끼리 겹치는 것을 센다. 일부러 기댄 것(lean)은 따로 센다.  python overlap.py a1.json ...
import json,sys,collections
from shapely.geometry import Polygon
from shapely.strtree import STRtree
JOIN={('gate','tower'),('tower','wall'),('gate','wall'),('wall','wall'),('nave-wall','nave-wall'),('nave-wall','rose-wall'),('terrace','terrace'),('gate','gate')}     # 한 건물의 이어진 부분
tot=0
for f in sys.argv[1:]:
    S=json.load(open(f))['solid']; g=[Polygon(s[1]).buffer(0) for s in S]; t=STRtree(g); A,B=t.query(g,predicate='intersects'); bad=[];lean=0
    for a,b in zip(A,B):
        if a>=b or g[a].intersection(g[b]).area<.02: continue
        k=tuple(sorted((S[a][0],S[b][0])))
        if k in JOIN: continue
        if S[a][2] or S[b][2]: lean+=1; continue
        c=g[a].intersection(g[b]).centroid; bad.append((k,round(g[a].intersection(g[b]).area,2),(round(c.x,1),round(c.y,1))))
    tot+=len(bad); print(f.split('/')[-1],'물건',len(S),'겹침',len(bad),'일부러 기댄 것',lean); [print('   ',b) for b in bad]
print('모두',tot); sys.exit(tot>0)
