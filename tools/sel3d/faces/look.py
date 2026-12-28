# the seven heads seen from the front with a millimetre grid: <id>.png to read the places of eyes and lips from, <id>.npz for faces.py. FACES: folder with the dumps, SKIN: colours of skin.py
import sys, os; F_=os.environ['FACES']+'/'; os.environ['RANGER']=os.environ['FACES']; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../ranger'); from ras import *
from PIL import ImageDraw; from multiprocessing import Pool
L=['archer-m','knight-m','knight-f','druid-m','druid-f','mage-m','mage-f']
def one(id):
    m=load(id); im=np.asarray(Image.open(SKIN+f'{id}_c.png').convert('RGB'),float); m['img']=im; P=m['P'].reshape(-1,3); I=m['I'].reshape(-1,3); H=m['H']; k=(H[I].mean(1)>.4); hd=np.array(m['head']); y0=-hd[13] if hd is not None else 1.5; a=dict(m); a['I']=I[k]
    q=P[np.unique(I[k])]; f=q[(np.abs(q[:,0])<.02)]; cy=y0+.045; N=1000; c,z,t=front(a,0,cy,.075,N); o=Image.fromarray(c.clip(0,255).astype('uint8')); d=ImageDraw.Draw(o)
    for g in range(-70,71,10): x=(g/75+1)*N/2; d.line([x,0,x,N],fill=(255,255,0) if g%50==0 else (90,90,0)); y=(1-g/75)*N/2; d.line([0,y,N,y],fill=(0,255,255) if g%50==0 else (0,90,90)); d.text((2,y),str(g),fill=(255,255,255)); d.text((x,2),str(g),fill=(255,255,255))
    np.savez(F_+f'{id}.npz',c=c,z=z,t=t,cy=cy); o.save(F_+f'{id}.png'); return id,y0,cy,len(np.unique(t))
if __name__=='__main__':
    for r in Pool(4).imap(one,L): print(r)
    o=Image.new('RGB',(4*620,2*620))
    for i,n in enumerate(L): o.paste(Image.open(F_+f'{n}.png').resize((620,620),Image.LANCZOS),(i%4*620,i//4*620))
    o.save(F_+'z.png')
