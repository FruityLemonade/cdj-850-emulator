import sys;sys.path.insert(0,'.')
from common import *
t=sys.argv[1]
exec(open('m3.py').read().split("if __name__")[0].split("t=sys.argv[1]\n")[1])
for c,s in CD.items():
  for v in ['A','B','C','D','E','OLA']:
    r,y=load(t,c,v);C,L=lags(r,y,s);Lm=S.medfilt(L.astype(float),5);o=[]
    for nm,lo,hi in(('kickattack',60,1000),('mid',300,8000)):
        er=env(bp(r,lo,hi),1.5);ey=env(bp(y,lo,hi),1.5);d=er[8:]-er[:-8]
        p,_=S.find_peaks(d,height=d.max()*.3,distance=70);res=[]
        for q in p+4:
            i=q/s;i=int(i+np.interp(i/1000,C,Lm))
            if i<150 or i>len(ey)-150:continue
            z=ey[i-25:i+25];res.append((20*np.log10((z[8:]-z[:-8]).max()/d[q-4]),i/1000*(s if c[0]=='k' else 1)))
        a=np.array(res);w=a[a[:,0].argsort()][:5]
        o.append(f'{nm} n{len(a)} mean{a[:,0].mean():.1f} <-3dB:{(a[:,0]<-3).sum()} <-6:{(a[:,0]<-6).sum()} '+' '.join(f'{b:.2f}({x:.0f})' for x,b in w))
    print(t[:4],c,v,' | '.join(o),flush=True)
