from lib import *
from multiprocessing import Pool
from a1 import lagtrack,onsets
def job(a):
  t,c,v=a;r=ref(t,c);rm=r.mean(1);y,sp=load(t,c,v);m=y.mean(1);out=[]
  tr=lambda s:s*sp if 'key' in c else s
  ts,L,C=lagtrack(bp(m,150,6000),bp(rm,150,6000),sp,int(.02*SR),int(.05*SR),int(.01*SR))
  # continuous copies drift at (1-sp) *1ms/ms ; jumps
  d=np.diff(L)-(1-sp)*10*1; ok=(C[1:]>.97)&(C[:-1]>.97); J=[(d[i]) for i in np.where(ok&(abs(d)>2)&(abs(d)<45))[0]]
  s='%-11s%-9s%s copyfrac %.2f jumps/s %.1f |jump| med %.0f p90 %.0f'%(t,c,v,np.nanmean(C>.97),len(J)/(len(m)/SR),np.median(np.abs(J)) if J else 0,np.percentile(np.abs(J),90) if J else 0)
  # attack loss list with times, bands M,H, plus pre-peaks
  for nm,lo,hi in(('H',4000,15000),('M',200,3000)):
    er=env(bp(rm,lo,hi),2);ey=env(bp(m,lo,hi),2);Z=[]
    for p in onsets(bp(rm,lo,hi)):
      q=int(p/sp)
      if p<4000 or q<4000 or p+4000>len(er) or q+4000>len(ey):continue
      A_=er[p-300:p+900].max();B=ey[q-1400:q+2000].max();Z.append((20*np.log10(B/A_),tr(q/SR)))
    Z.sort();z=np.array([q[0] for q in Z]);s+=' | %s att mean %.2f <-3dB %.1f%% worst '%(nm,z.mean(),100*(z<-3).mean())+' '.join('%.1f@%.2f'%q for q in Z[:4])
  return s
if __name__=='__main__':
  with Pool(3) as p:
    for s in p.imap(job,[(t,c,v) for c in CO for t in T for v in 'ABCD']):print(s)
