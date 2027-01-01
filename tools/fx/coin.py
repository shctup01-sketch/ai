# 루엔 소리: 실제 동전 녹음(Kenney RPG Audio, CC0)을 낮고 묵직하게 다듬어 겹친다
# python coin.py <재료 폴더(.../kenney_rpg_audio/Audio)> <나올 폴더>   cn1~3: 집어 주머니에 넣기, cd1~3: 바닥에 떨어지기
import sys,os,subprocess,numpy as np
SRC,OUT=sys.argv[1:3]; SR=44100; os.makedirs(OUT,exist_ok=True)
def rd(n): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{SRC}/{n}.ogg','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
def rate(a,r): n=int(len(a)/r); return np.interp(np.arange(n)*r,np.arange(len(a)),a)
def eq(a,P):   # [(가운데 Hz, 폭 옥타브, dB)...] + 위아래 깎기
    F=np.fft.rfft(a,len(a)+SR//4); f=np.maximum(np.fft.rfftfreq(len(a)+SR//4,1/SR),1); g=np.zeros_like(f)
    for c,w,d in P: g+=d*np.exp(-.5*(np.log2(f/c)/w)**2)
    return np.fft.irfft(F*10**(g/20))[:len(a)+SR//8]
def fade(a,i=.002,o=.05): a=a.copy(); n,m=int(i*SR),int(o*SR); a[:n]*=np.linspace(0,1,n); a[-m:]*=np.linspace(1,0,m)**2; return a
def grains(a):   # 짤랑 하나하나
    e=np.abs(a); k=int(.004*SR); e=np.convolve(e,np.ones(k)/k,'same'); on=[]; last=-9999
    for i in range(k,len(a)-k,k//2):
        if e[i]>1.9*e[max(0,i-k*2)]+.01 and i-last>.028*SR: on.append(max(0,i-int(.002*SR))); last=i
    on.append(len(a)); return [a[p:min(q,p+int(.16*SR))] for p,q in zip(on,on[1:]) if q-p>.02*SR]
c1,c2,lt,ls,cl=(rd(n) for n in('handleCoins','handleCoins2','dropLeather','handleSmallLeather','cloth2')); G=grains(c1)+grains(c2); G=[g/np.abs(g).max() for g in G]; print('짤랑',len(G))
HEAVY=[(1500,.8,5),(2600,.7,3),(6500,.7,-5),(11000,.8,-16),(19000,.8,-30)]
def mix(L,sec):
    o=np.zeros(int(sec*SR))
    for t,a,v in L: i=int(t*SR); m=min(len(a),len(o)-i); o[i:i+m]+=a[:m]*v
    return o
def save(n,a,pk):
    a=np.tanh(a/np.abs(a).max()*1.25); a=fade(a/np.abs(a).max()*pk,.001,.06); subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-b:a','96k',f'{OUT}/{n}.mp3'],input=a.astype(np.float32).tobytes(),check=True); print(n,round(len(a)/SR,2),'초',os.path.getsize(f'{OUT}/{n}.mp3'),'바이트')
for k in range(3):
    R=np.random.default_rng(40+k); r=[.70,.76,.66][k]; body=eq(rate(c1[int([0,.1,.22][k]*SR):int([.5,.62,.8][k]*SR)],r),HEAVY); body=fade(body/np.abs(body).max(),.006,.16)
    L=[(0,fade(eq(rate(ls,.9),[(500,1,3),(6000,1,-9)]),.01),1.5),(.045,body,.8),(.25,fade(eq(rate(c2,.74+.05*k),HEAVY)),2.4),(.30,eq(rate(lt,.92-.05*k),[(160,.8,2),(4000,1,-10)]),.5)]
    for j in range(4): g=G[R.integers(len(G))]; L.append((.30+.055*j+R.random()*.03,fade(eq(rate(g,.62+.16*R.random()),HEAVY),.001,.03),.42*.74**j))
    save(f'cn{k+1}',mix(L,.78),.8)
    L=[]; t=0.01; n=[5,6,7][k]   # 떨어지기: 흙에 툭, 서로 부딪혀 짤랑, 잦아듦
    for j in range(n):
        g=G[R.integers(len(G))]; v=.9*.74**j; L+=[(t,fade(eq(rate(g,.58+.2*R.random()),HEAVY),.001,.04),v),(t,fade(eq(rate(lt,1.5+.5*R.random())[:int(.07*SR)],[(5000,1,-12)]),.002,.03),v*.9)]; t+=(.11*.8**j+.018)*(.7+.6*R.random())
    save(f'cd{k+1}',mix(L,min(.8,t+.3)),.7)
