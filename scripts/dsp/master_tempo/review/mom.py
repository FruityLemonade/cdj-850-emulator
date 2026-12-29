import sys; from lib import *; from a1 import lagtrack
k=np.hanning(int(.03*SR));k/=k.sum()
E=lambda x,lo,hi:20*np.log10(np.sqrt(np.maximum(S.oaconvolve(bp(x,lo,hi)**2,k,'same')[::441],0))+1e-5)
Mo=[('Energize','key_down2',7.95),('Energize','key_down2',9.29),('Stardust','key_up2',11.60),('Stardust','key_down2',2.63),('Stardust','key_down2',5.97),('Stardust','tempo-8%',29.4),
('Energize','key_up2',7.88),('Equazion 4','key_up2',3.82),('Stardust','key_down2',1.65),('Stardust','key_down2',11.67),('Stardust','tempo+6%',36.8)]
for t,c,w in Mo:
  r=ref(t,c).mean(1); s='%-11s%-10s%6.2f'%(t,c,w)
  for v in sys.argv[1].split(','):
    y,sp=load(t,c,v); m=y.mean(1); f=sp if 'key' in c else 1; w0=w/f       # seconds in y
    a,b=int((w0-.3)*SR),int((w0+.3)*SR)
    ts,l,cc=lagtrack(bp(m[max(0,a-SR):b+SR],150,6000),bp(r,150,6000)[max(0,int((max(0,a-SR))*sp)):],sp,int(.03*SR),int(.05*SR),int(.02*SR)); tt=ts+max(0,a-SR)/SR
    d=abs(np.diff(l)-(1-sp)*20); d[(cc[1:]<.93)|(cc[:-1]<.93)]=0; q=abs(tt[1:]-w0)<.3; o=[d[q].max() if q.any() else 0]
    for lo,hi in((35,120),(120,250)):
      A=E(r,lo,hi);B=E(m,lo,hi);ti=np.arange(len(B))*.01*sp; L=np.min([np.interp(ti+z,np.arange(len(A))*.01,A) for z in np.arange(-.03,.031,.005)],0); q=(abs(np.arange(len(B))*.01-w0)<.3)&(L>np.percentile(A,40)); o.append(max(0,(L-B)[q].max()) if q.any() else 0)
    s+=' | %s jump %4.1f bass -%4.1f lowmid -%4.1f'%((v,)+tuple(o))
  print(s)
