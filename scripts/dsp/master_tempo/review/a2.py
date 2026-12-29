from lib import *
from multiprocessing import Pool
import pickle
from a1 import lagtrack,onsets
def ibp(x,lo,hi): return bp(x,lo,hi)
def job(a):
  t,c,v=a; r=ref(t,c); y,sp=(r.copy(),1.0) if v=='R' else load(t,c,v)
  tr=lambda s: s*sp if 'key' in c else s   # processed-file seconds
  m=y.mean(1);rm=r.mean(1);o={};ev={}
  # --- hits: hf (5-15k) & mid
  for nm,lo,hi in(('H',5000,15000),('M',200,3000)):
    xr=bp(rm,lo,hi);xy=bp(m,lo,hi);er=env(xr,3);ey=env(xy,3);g=np.sqrt((xy**2).mean()/(xr**2).mean())
    ey/=g;Y=int(.03*SR);dbl=[];amp=[];wh=[]
    on=onsets(xr)
    for p in on:
      q=int(p/sp)
      if p<6000 or p+6000>len(er) or q<6000 or q+6000>len(ey):continue
      w0,w1=-int(.012*SR),int(.02*SR)
      pr=p+w0+er[p+w0:p+w1].argmax(); a_=er[pr-1500:pr+3000]
      # align by best env match
      seg=ey[q-Y-1500+pr-p:q+Y+3000+pr-p]
      z=er[pr-1500:pr+1500]; l=len(z); cc=S.fftconvolve(seg[:len(seg)-1500],z[::-1],'valid')
      cs=np.cumsum(np.r_[0,seg[:len(seg)-1500]**2]);cc/=np.sqrt(cs[l:]-cs[:-l]+1e-9);k=cc.argmax()
      b=seg[k:k+4500]
      if len(b)<4500:continue
      pk=a_[1500]; tol=maximum_filter1d(a_,int(.012*SR))
      ex=np.maximum(b-tol,0)/pk; ex[1500-130:1500+130]=0
      dbl.append(ex.max()); amp.append(20*np.log10(b[1500-150:1500+150].max()/pk)); wh.append((ex.max(),tr(q/SR),(ex.argmax()-1500)/SR*1e3))
    amp=np.array(amp);dbl=np.array(dbl)
    o[nm+'dbl%']=100*(dbl>.35).mean();o[nm+'exc']=100*dbl.mean();o[nm+'ampSD']=amp.std();o[nm+'lost%']=100*(amp<-3).mean()
    wh.sort(reverse=True);ev[nm]=wh[:6]; bad=np.argsort(amp)[:4]; ev[nm+'lost']=[(round(amp[i],1),) for i in bad]
  # --- bass
  xr=bp(rm,35,120);xy=bp(m,35,120)
  hr=S.hilbert(xr);hy=S.hilbert(xy);n=int(.01*SR);k=np.hanning(int(.03*SR));k/=k.sum()
  Er=20*np.log10(S.oaconvolve(abs(hr),k,'same')[::n]+1e-6);Ey=20*np.log10(S.oaconvolve(abs(hy),k,'same')[::n]+1e-6)
  ti=np.arange(len(Ey))*.01*sp; best=None
  R_=np.array([np.interp(ti+d,np.arange(len(Er))*.01,Er) for d in np.arange(-.03,.031,.005)])
  loud=np.interp(ti,np.arange(len(Er))*.01,Er)>np.percentile(Er,40)
  lo_=R_.min(0);hi_=R_.max(0); dv=np.where(Ey<lo_,Ey-lo_,np.where(Ey>hi_,Ey-hi_,0));dv[:20]=0;dv[-20:]=0
  o['Bdip%']=100*(dv[loud]<-2).mean();o['Bbump%']=100*(dv[loud]>2).mean();o['Brms']=np.sqrt((dv[loud]**2).mean())
  i=np.where(loud,dv,0).argsort()[:200];s=[]
  for j in i:
    if all(abs(tr(j*.01)-q[0])>.5 for q in s): s.append((tr(j*.01),dv[j]))
  ev['bass']=s[:5]
  def fi(h): 
    f=np.diff(np.unwrap(np.angle(h)))*SR/2/np.pi;f=S.oaconvolve(f,k,'same')[::n];return f
  fr=fi(hr);fy=fi(hy);F=np.array([np.interp(ti+d,np.arange(len(fr))*.01,fr) for d in np.arange(-.03,.031,.005)])[:,:len(fy)]
  z=loud[:len(fy)].copy();z[:20]=0;z[-20:]=0;fd=np.where(fy<F.min(0),fy-F.min(0),np.where(fy>F.max(0),fy-F.max(0),0))[z]
  o['Bfreq%']=100*(abs(fd)>5).mean()
  # --- tonality / roughness: 4096 STFT excess vs ref tolerance
  def sg(x,N,h): 
    f,tt,Z=S.stft(x,SR,nperseg=N,noverlap=N-h);return f,tt,20*np.log10(abs(Z)+1e-6)
  for nm,N in(('T8k',8192),('T1k',1024)):
    f,t1,Zr=sg(rm,N,512);_,t2,Zy=sg(m,N,512)
    fb=(f>150)&(f<12000);Zr=Zr[fb];Zy=Zy[fb]
    Zr-=0;Zy-=np.median(Zy)-np.median(Zr)
    D=[]
    for d in np.arange(-.024,.0241,.004):
      ix=np.clip(np.round((t2*sp+d)/(512/SR)).astype(int),0,Zr.shape[1]-1);D.append(abs(Zy-Zr[:,ix]).mean(0))
    D=np.min(D,0);o[nm]=D[20:-20].mean();o[nm+'p95']=np.percentile(D[20:-20],95)
    if N==1024:
      s=[]
      for j in D.argsort()[::-1]:
        if 20<j<len(D)-20 and all(abs(tr(t2[j])-q[0])>.5 for q in s): s.append((tr(t2[j]),D[j]))
        if len(s)>4:break
      ev['spec']=s
  # modulation 8-60Hz of band envelopes (roughness) in third-oct-ish bands
  mo=[]
  for lo in(250,400,630,1000,1600,2500,4000):
    ab=lambda x:abs(S.hilbert(bp(x,lo,lo*1.26)))
    def md(x):
      e=ab(x)[::100];fs=441;f,P=S.welch(e/e.mean(),fs,nperseg=1024);q=(f>15)&(f<70);return P[q].sum()
    mo.append(10*np.log10(md(m)/md(rm)))
  o['rough']=np.mean(mo)
  # stereo: IC and ILD change
  def st(x):
    f,_,L=S.stft(x[:,0],SR,nperseg=2048);_,_,Q=S.stft(x[:,1],SR,nperseg=2048);q=(f>200)&(f<10000);L=L[q];Q=Q[q]
    return np.real((L*Q.conj()).sum(1))/np.sqrt((abs(L)**2).sum(1)*(abs(Q)**2).sum(1)),10*np.log10((abs(L)**2).sum(1)/(abs(Q)**2).sum(1))
  a1,b1=st(y);a2,b2=st(r);o['ICrms']=np.sqrt(((a1-a2)**2).mean());o['ILDrms']=np.sqrt(((b1-b2)**2).mean())
  h=bp(y,14000,None) if 0 else np.diff(y,3,axis=0);o['kurt']=abs(h).max()/h.std()
  return t,c,v,o,ev
if __name__=='__main__':
  with Pool(3) as p:R=p.map(job,[(t,c,v) for c in CO for t in T for v in 'RABCD'],chunksize=1)
  pickle.dump(R,open('a2.pkl','wb'));H=list(R[0][3])
  print('%-22s'%''+' '.join('%7s'%h for h in H))
  for t,c,v,o,e in R:print('%-11s%-10s%s'%(t,c,v)+' '.join('%7.2f'%o[h] for h in H))
  print('MEANS')
  for g in('tempo','key'):
    for v in 'RABCD':print('%-22s'%(g+v)+' '.join('%7.2f'%np.mean([o[h] for t,c,w,o,e in R if w==v and g in c]) for h in H))
  for t,c,v,o,e in R:
    if v!='R':print(t,c,v,{k:[tuple(round(float(x),2) for x in q) for q in z[:3]] for k,z in e.items()})
