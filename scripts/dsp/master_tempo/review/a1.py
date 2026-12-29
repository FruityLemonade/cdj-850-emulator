from lib import *
from multiprocessing import Pool
def lagtrack(y,x,sp,W,R,hop):
  ts=np.arange(.3*SR,len(y)-.3*SR-W,hop).astype(int);L=[];C=[]
  for p in ts:
    a=y[p:p+W]; c0=int((p+W/2)*sp-W/2); s=x[max(0,c0-R):c0+R+W]
    if c0-R<0 or len(s)<W+2*R: L.append(np.nan);C.append(np.nan);continue
    c=S.fftconvolve(s,a[::-1],'valid'); e=np.convolve(s*s,np.ones(W),'valid') if 0 else np.cumsum(np.r_[0,s*s]); e=e[W:]-e[:-W]
    n=c/np.sqrt(e*(a*a).sum()+1e-9); k=n.argmax(); L.append((k-R)/SR*1000);C.append(n[k])
  return ts/SR,np.array(L),np.array(C)
def onsets(x):
  h=bp(x,None,None) if 0 else x
  e=env(x,4); d=np.log(e[220:]+1e-3)-np.log(e[:-220]+1e-3) ; e2=e[220:]
  d=d*(e2>np.percentile(e2,50)); pk,_=S.find_peaks(d,height=.6,distance=int(.09*SR)); return pk+110
def job(a):
  t,c,v=a; r=ref(t,c)
  if v=='R':
    # control: plain varispeed-free: reference vs itself w/ time identity
    y,sp=r.copy(),1.0
  else: y,sp=load(t,c,v)
  m=y.mean(1);rm=r.mean(1);o=[]
  # waveform match in bands with 30ms windows
  for lo,hi,W in((None,150,.06),(150,2000,.03),(4000,None,.012)):
    ts,L,C=lagtrack(bp(m,lo,hi),bp(rm,lo,hi),sp,int(W*SR),int(.045*SR),int(.05*SR))
    o+= [np.nanmedian(C),np.nanstd(L)]
  # onsets per band
  for lo,hi in((40,150),(200,3000),(5000,15000)):
    xr=bp(rm,lo,hi);xy=bp(m,lo,hi);w=6 if lo>100 else 16
    er=env(xr,w if lo>100 else 16);ey=env(xy,w)
    if lo>4000: er=env(xr,2);ey=env(xy,2)
    on=onsets(xr) if lo>100 else S.find_peaks(np.gradient(env(xr,16)),distance=int(.25*SR),height=.35*np.gradient(env(xr,16)).max())[0]
    J=[];P=[];K=[]
    N=int(.05*SR);M=int(.03*SR)
    for p in on:
      q=int(p/sp)
      if p<2*N or p+2*N>len(er) or q<2*N or q+2*N>len(ey):continue
      a=er[p-N:p+N];b=ey[q-N-M:q+N+M];da=np.diff(np.log(a+3e-3*0+a.max()*.02));db=np.diff(np.log(b+b.max()*.02))
      cc=S.fftconvolve(db,da[::-1],'valid');k=cc.argmax();J.append((k-M)/SR*1e3);K.append(cc[k]/np.sqrt((da**2).sum()*(db[k:k+len(da)]**2).sum()))
      # pre-energy: -20..-3 ms before onset relative to 0..15 after
      q2=q-M+k;g=lambda e,z:10*np.log10((e[z-int(.02*SR):z-int(.004*SR)]**2).mean()/(e[z:z+int(.015*SR)]**2).mean())
      P.append(g(ey,q2)-g(er,p))
    J=np.array(J);J=J-np.median(J)
    o+=[np.sqrt((J**2).mean()),np.percentile(abs(J),95),np.mean(K),np.mean(P),np.percentile(P,90),len(J)]
  # band levels
  f,a=S.welch(m,SR,nperseg=8192);_,b=S.welch(rm,SR,nperseg=8192)
  for lo,hi in((30,60),(60,120),(120,500),(500,2000),(2000,6000),(6000,12000),(12000,17000)):
    z=(f>=lo)&(f<hi);o.append(10*np.log10(a[z].sum()/b[z].sum()))
  return a_(t,c,v,o)
def a_(t,c,v,o): return t,c,v,o
if __name__=='__main__':
  jobs=[(t,c,v) for c in CO for t in T for v in ('RABCD')]
  import pickle
  with Pool(3) as p: R=p.map(job,jobs)
  pickle.dump(R,open('a1.pkl','wb'))
  H='LoCor LoLagSD MidCor MidLagSD HiCor HiLagSD'.split()+[b+n for b in('K','M','H') for n in('jit','j95','shape','pre','pre90','n')]+['30','60','120','500','2k','6k','12k']
  for i in range(0,len(H),12):
    print('\n%-22s'%''+' '.join('%8s'%h for h in H[i:i+12]))
    for t,c,v,o in R: print('%-10s%-10s%s '%(t,c,v)+' '.join('%8.2f'%q for q in o[i:i+12]))
