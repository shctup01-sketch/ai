# 그림에서 잰 칼 자리(방향마다 본 칼자루 끝과 칼끝)로 칸마다의 입체 자리를 푼다: python slash_fit.py <칼길.json> slash_blade.json <knight_m|knight_f> [옛 길이에 견준 배율: 주면 적는다]
import json,math,sys,numpy as np
K=json.load(open(sys.argv[1],encoding='utf-8'))['칼']['sw_oath']; B=json.load(open(sys.argv[2])); ch=sys.argv[3]; p=B[ch]['p']
def fit(p):
    sp,cp=math.sin(p),math.cos(p); out=[]; res=[]
    for c in range(len(K[0])):
        row=[]
        for e in(0,1):
            A=[];y=[]
            for d in range(8):
                t=d*math.pi/4; C,S=math.cos(t),math.sin(t); X,Y=K[d][c][e]; A+=[[C,0,S],[-S*sp,-cp,C*sp]]; y+=[X-96,Y]
            s=np.linalg.lstsq(np.array(A),np.array(y),rcond=None)[0]; row+=list(s); res.append(np.abs(np.array(A)@s-y).max())
        out.append(row)
    return np.array(out),np.array(res)
ps=[(fit(q)[1].mean(),q) for q in np.arange(.40,.56,.01)]; print('가장 잘 맞는 기울기',min(ps)); f,r=fit(p); old=np.array(B[ch]['f'])
L=lambda f:np.linalg.norm(f[:,3:]-f[:,:3],axis=1); print('길이 옛',L(old).round(1),'새',L(f).round(1),'어긋남',r.reshape(-1,2).max(1).round(1))
if len(sys.argv)>4:   # 칼자루 쪽은 옛 비례(손 바로 위)로 맞춘다: 새 값은 칼자루 맨 끝까지라 길다
    n=round(55.5*float(sys.argv[4]),1); d=f[:,3:]-f[:,:3]; d/=np.linalg.norm(d,axis=1)[:,None]; f[:,:3]=f[:,3:]-d*n; B[ch]['f']=[[round(float(v),2) for v in q] for q in f]; B[ch]['len']=n; json.dump(B,open(sys.argv[2],'w'),separators=(',',':')); print('적음',n)
