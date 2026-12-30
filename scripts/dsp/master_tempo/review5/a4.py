from lib import *
import pickle
R=pickle.load(open('r.pkl','rb'))
from scipy.stats import t as T
M={}
def joins(t,m,v,b='mid'):
    o=np.load(f'tr_{t[:3]}_{m}_{v}_{b}.npy'); p=(o[:,0]*(SPD[m]-1)+o[:,1])/44.1; g=o[:,2]>.97; o=o[g];p=p[g]
    k=np.abs(np.diff(p))>.6; return o[1:][k,0]/SR,np.diff(p)[k]
def add(k,t,m,v,x): M.setdefault(k,{})[t,m,v]=x
for (t,m),res in R.items():
  for v,d in res.items():
    for b in ('bass','mid','high'):
      for nm in ('loose','tight'):
        for z in ('dip','bump'):
          x=d[b,nm,z]; add(f'{b} {nm} {z} mean dB',t,m,v,x.mean())
          add(f'{b} {nm} {z} %>3dB',t,m,v,100*(x>3).mean())
      add(f'{b} level',t,m,v,d[b,'lev'])
    c=d['click']; add('click >6dB events/min',t,m,v,((c[1:]>6)&(c[:-1]<=6)).sum()/len(c)*SR/44*60)
    A=d['att']; ok=A[:,3]>.7
    add('att n',t,m,v,len(A)); add('att lost %(ncc<.7)',t,m,v,100*(~ok).mean())
    add('att lagsd ms',t,m,v,A[ok,2].std()); add('att p95-p5',t,m,v,np.ptp(np.percentile(A[ok,2],[5,95])))
    add('att peak mean',t,m,v,A[:,4].mean()); add('att peak<-2dB %',t,m,v,100*(A[:,4]<-2).mean()); add('att peak>+1.5 %',t,m,v,100*(A[:,4]>1.5).mean())
    add('att post exc>3dB %',t,m,v,100*(A[:,5]>3).mean());add('att pre exc>6dB %',t,m,v,100*(A[:,6]>6).mean())
    add('att double>.35 %',t,m,v,100*(A[:,7]>.35).mean())
    add('att double>.5 %',t,m,v,100*(A[:,7]>.5).mean())
    add('spec err mean',t,m,v,d['spec'].mean()); add('spec err p95',t,m,v,np.percentile(d['spec'],95))
    jt,js=joins(t,m,v); add('joins/s',t,m,v,len(jt)/40); add('join size ms',t,m,v,np.median(np.abs(js)))
    lo=np.load(f'tr_{t[:3]}_{m}_{v}_low.npy'); mi=np.load(f'tr_{t[:3]}_{m}_{v}_mid.npy')
    dl=dict((int(c),(l,n)) for c,l,n in lo[:,:3]); q=np.array([(l-dl[int(c)][0]) for c,l,n in mi[:,:3] if n>.98 and int(c) in dl and dl[int(c)][1]>.98])/44.1
    add('bass-vs-mid shift>2ms %',t,m,v,100*(abs(q)>2).mean()); q2=q[abs(q)<25]; add('bass-mid sd(<25ms)',t,m,v,q2.std())
pickle.dump(M,open('M.pkl','wb'))
if __name__=='__main__':
  for gn,ms in (('TEMPO',MO[:2]),('KEY',MO[2:])):
    print('\n',gn,'  A B C | A-B: mean diff, sign count (A higher /8), t | A-C | B-C')
    for k,x in M.items():
      a={v:np.array([x[t,m,v] for t in TR for m in ms]) for v in 'ABC'}
      s=f'{k:28s}'+' '.join(f'{a[v].mean():7.2f}' for v in 'ABC')
      for p,q in ('AB','AC','BC'):
        dd=a[p]-a[q]; s+=f' | {dd.mean():+6.2f} {(dd>0).sum()}/8 t={dd.mean()/(dd.std(ddof=1)/8**.5+1e-9):+.1f}'
      print(s)
