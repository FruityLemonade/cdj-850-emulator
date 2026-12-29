from lib import *
from a1 import lagtrack
k=np.hanning(int(.04*SR));k/=k.sum()
E=lambda x,lo,hi:20*np.log10(np.sqrt(np.maximum(S.oaconvolve(bp(x,lo,hi)**2,k,'same')[::441],0))+1e-5)
def top(v,t,n=4):
  s=[]
  for j in np.argsort(-v):
    if all(abs(t[j]-q[0])>.6 for q in s): s.append((round(float(t[j]),2),round(float(v[j]),1)))
    if len(s)==n:break
  return s
for t in('Energize','Equazion 4','Stardust'):
 for c in('key_up2','key_down2','tempo+6%'):
  rm=ref(t,c).mean(1)
  for v in 'AC':
    y,sp=load(t,c,v);m=y.mean(1);f=sp if 'key' in c else 1
    Er,Ey=E(rm,120,250),E(m,120,250);ti=np.arange(len(Ey))*.01*sp
    L=np.min([np.interp(ti+d,np.arange(len(Er))*.01,Er) for d in np.arange(-.03,.031,.005)],0)
    q=np.maximum(L-Ey,0)*(L>Er.max()-20);q[:20]=0;q[-20:]=0
    print(t,c,v,'150Hz dropouts',top(q,np.arange(len(q))*.01*f))
    if v=='C':
      ts,l,cc=lagtrack(bp(m,150,6000),bp(rm,150,6000),sp,int(.03*SR),int(.05*SR),int(.02*SR))
      d=abs(np.diff(l)-(1-sp)*20);d[(cc[1:]<.97)|(cc[:-1]<.97)]=0
      print('   C jumps ms',top(d,ts[1:]*f), 'lag range p1-p99',np.nanpercentile(l[cc>.97],[1,99]).round(1))
