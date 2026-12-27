# the sound of 체인 바인드 from recordings of real chain (all CC0, freesound.org; see docs/assets-music.md): python3 chain.py <folder with <id>.mp3> <out>  -> ch1 throw, ch2 bite, ch3 drag, ch4 wound round and drawn tight
import sys,subprocess,numpy as np; from scipy import signal
SRC,OUT=sys.argv[1:]; SR=44100
def load(i): r=subprocess.run(['ffmpeg','-v','error','-i',f'{SRC}/{i}.mp3','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout; return np.frombuffer(r,'f4').astype(float)
def cut(i,a,d,fi=.004,fo=.08,rate=1.):   # rate < 1: a thicker chain
    x=load(i)[int(a*SR):int((a+d*rate)*SR)]; n=int(len(x)/rate); x=np.interp(np.arange(n)*rate,np.arange(len(x)),x); k=np.ones(n); f=int(fi*SR); k[:f]=np.linspace(0,1,f); f=min(n,int(fo*SR)); k[-f:]*=np.linspace(1,0,f)**1.6; x=x*k; return x/np.sqrt(np.mean(x**2)+1e-12)
def band(x,lo=None,hi=None): 
    if lo: x=signal.sosfilt(signal.butter(2,lo,'hp',fs=SR,output='sos'),x)
    if hi: x=signal.sosfilt(signal.butter(2,hi,'lp',fs=SR,output='sos'),x)
    return x
def mix(d,*L):
    o=np.zeros(int(d*SR))
    for x,at,g in L: a=int(at*SR); n=min(len(x),len(o)-a); o[a:a+n]+=x[:n]*g
    return o
def out(n,o,rms):   # links are sharp: their points are rounded a little, so that the body can be heard; the top is dulled as in open air
    o=band(o,45,9500); o=np.tanh(o/np.sqrt(np.mean(o**2))*.25)/.25; f=int(.03*SR); o[-f:]*=np.linspace(1,0,f); w=int(.08*SR); m=np.sqrt(signal.fftconvolve(o**2,np.ones(w)/w,'same').max()); o*=rms/m; p=np.abs(o).max(); o*=min(1,.95/p)
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-b:a','96k','-map_metadata','-1',f'{OUT}/{n}.mp3'],input=o.astype('f4').tobytes(),check=True); print(n,round(len(o)/SR,2),'s loudest 80 ms',round(m*rms/m,2),'peak',round(np.abs(o).max(),2))
out('ch1',mix(.5,(cut(386174,.48,.46,.03,.2,.9),0,1),(band(cut(849963,1.0,.4,.05,.2,.95),300),.02,.5)),.2)
out('ch2',mix(.55,(cut(797655,.02,.5,.001,.3,.85),0,1),(band(cut(386218,0,.35,.001,.2,.7),None,700),0,1.1)),.36)
out('ch3',mix(.62,(cut(611671,6.79,.55,.004,.22,.85),0,1),(cut(453301,.35,.5,.02,.25,.85),.04,.7)),.27)
out('ch4',mix(.95,(cut(453301,.21,.62,.002,.3,.8),0,1),(cut(167913,.02,.5,.004,.3,.8),.06,.7),(band(cut(386218,0,.4,.001,.25,.6),None,900),.36,1.5),(cut(797655,.02,.4,.001,.3,.75),.36,.8)),.34)
