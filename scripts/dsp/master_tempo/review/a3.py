from lib import *
from multiprocessing import Pool
from a1 import lagtrack
import pickle
def job(a):
  t,c,v=a;r=ref(t,c);y,sp=(r.copy(),1.0) if v=='R' else load(t,c,v);m=y.mean(1);rm=r.mean(1);o={}
  f,a1=S.welch(m,SR,nperseg=16384);_,b=S.welch(rm,SR,nperseg=16384)
  for lo,hi in((90,120),(120,150),(150,180),(180,220),(220,270),(270,350)):
    z=(f>=lo)&(f<hi);o['%d'%lo]=10*np.log10(a1[z].sum()/b[z].sum())
  # crossover-zone notches: 110-250 envelope 40ms vs ref tolerance
  k=np.hanning(int(.04*SR));k/=k.sum();n=441
  E=lambda x:20*np.log10(np.sqrt(np.maximum(S.oaconvolve(bp(x,120,250)**2,k,'same')[::n],0))+1e-5)
  Er,Ey=E(rm),E(m);ti=np.arange(len(Ey))*.01*sp;R_=np.array([np.interp(ti+d,np.arange(len(Er))*.01,Er) for d in np.arange(-.025,.026,.005)])
  L=R_.min(0);dv=np.minimum(Ey-L,0);z=R_[5]>np.percentile(Er,40);z[:20]=0;z[-20:]=0;o['XOdip3%']=100*(dv[z]<-3).mean();o['XOdip6%']=100*(dv[z]<-6).mean()
  # low vs mid timing skew
  hop=int(.05*SR);W=int(.12*SR);q=int(.03*SR)
  t1,l1,c1=lagtrack(bp(m,35,130),bp(rm,35,130),sp,W,q,hop);t2,l2,c2=lagtrack(bp(m,300,3000),bp(rm,300,3000),sp,W,q,hop)
  K=min(len(l1),len(l2));d=(l1[:K]-l2[:K])[(c1[:K]>.93)&(c2[:K]>.75)];d=d[~np.isnan(d)];d=d-np.median(d) if len(d) else np.array([0]);o['skewSD']=d.std();o['skew>8%']=100*(abs(d)>8).mean()
  # splice-rate & jumps with mid band fine lag
  # tone purity: stable partials from ref (long STFT), residual sidebands
  N=16384;H=2048;w='blackmanharris'
  f,ta,Zr=S.stft(rm,SR,w,N,N-H);_,tb,Zy=S.stft(m,SR,w,N,N-H);Zr=abs(Zr);Zy=abs(Zy);P=[];PF=[]
  for j in range(4,len(tb)-4):
    i=int(round(tb[j]*sp/(H/SR)))
    if i<4 or i>=len(ta)-4:continue
    A_=Zr[:,i];pk,_=S.find_peaks(A_[:1500],height=A_.max()*.01)
    for p in pk:
      if p<60:continue
      s=lambda B,p:B[p-3:p+4].max()/ (np.sqrt((B[p-14:p-5]**2).mean()+(B[p+6:p+15]**2).mean())+1e-9)
      a0=s(A_,p)
      if a0>18: # >25 dB prominent
        P.append(20*np.log10(s(Zy[:,j],p)/a0))
        PF.append(20*np.log10(Zy[p-3:p+4,j].max()/A_[p-3:p+4].max()))
  o['toneN']=len(P);o['toneDirt']=-np.mean(P) if P else 0;o['toneP90']=-np.percentile(P,10) if P else 0;o['toneAmpSD']=np.std(PF) if P else 0
  # peak growth vs ref in raw file + crest of 99.99
  raw=ref(t,c) if v=='R' else sf.read(f'{A}{t}__{c}__{v}.wav')[0]
  up=S.resample_poly(raw,4,1,axis=0);o['TP']=20*np.log10(abs(up).max()/ .5623);o['p99.9']=20*np.log10(np.percentile(abs(raw),99.9)/np.percentile(abs(r),99.9))
  up=np.abs(raw);o['>ref/s']=(up.max(1).reshape(-1)[:len(up)//441*441].reshape(-1,441).max(1)>.5663).sum()/(len(raw)/SR)
  return t,c,v,o
if __name__=='__main__':
  with Pool(3) as p:R=p.map(job,[(t,c,v) for c in CO for t in T for v in 'RABCD'],chunksize=1)
  H=list(R[0][3]);print('%-22s'%''+' '.join('%8s'%h for h in H))
  for t,c,v,o in R:print('%-11s%-10s%s'%(t,c,v)+' '.join('%8.2f'%o[h] for h in H))
  for g in('tempo','key'):
    for v in 'RABCD':print('%-22s'%(g+v)+' '.join('%8.2f'%np.mean([o[h] for t,c,w,o in R if w==v and g in c]) for h in H))
