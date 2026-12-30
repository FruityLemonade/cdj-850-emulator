from common import *; import sys,json
from scipy.signal import find_peaks
from concurrent.futures import ProcessPoolExecutor
F=1000 # env rate
BE={'kick':(35,140),'mid':(900,4000),'hat':(7000,15000)}
def env(x,b):
    e=bp(x,*b); p=(e**2).mean(1) if e.ndim>1 else e**2
    p=gaussian_filter1d(p,SR*(.006 if b[0]<100 else .0015)); n=int(len(p)/SR*F); return np.sqrt(np.maximum(np.interp(np.arange(n)/F,np.arange(len(p))/SR,p),0))
def onsets(e,low):
    k=30 if low else 12
    r=np.zeros_like(e); pre=np.array([e[max(0,i-k-10):i-9 if i>9 else 1].mean() for i in range(len(e))])
    pk,_=find_peaks(e,distance=100,height=np.percentile(e,99)*.35)
    return [p for p in pk if pre[p]<(.6 if low else .35)*e[p] and 300<p<len(e)-400]
def att(e,p):  # half-max time before peak
    i=p
    while i>0 and e[i]>.5*e[p] and p-i<80:i-=1
    return i
def meas(er,eo,s,ons):
    R=[]
    # const offset est
    res=[]
    for p in ons:
        a=att(er,p); c=a/s; lo=int(c-35);hi=int(c+45)
        if lo<120 or hi+200>len(eo): continue
        w=np.arange(-60,130); rf=np.interp(a+w,np.arange(len(er)),er)   # natural-speed copy
        best=None
        for l in range(lo,hi):
            seg=eo[l-25:l+40]; q=((seg-rf[35:100])**2).sum()
            if best is None or q<best[0]: best=(q,l)
        l=best[1]; o=eo[l-60:l+130]; pk=er[p]
        # allow natural or stretched decay: ref upper env
        up=np.maximum(np.maximum.reduce([np.roll(rf,j) for j in range(-8,9)]),np.interp(a+w*s,np.arange(len(er)),er))
        ex=(o-up)/pk
        R.append((a/F,l-c,20*np.log10(o[55:100].max()/rf[55:100].max()),10*np.log10((o[55:110]**2).sum()/(rf[55:110]**2).sum()),ex[5:52].max(),ex[75:125].max(),l/F))
    return np.array(R)
def job(a):
    t,m=a;x=ref(t);r={}
    for k,b in BE.items():
        er=env(x,b);on=onsets(er,k=='kick')
        for v in 'ABCDE': r[f'{v}_{k}']=meas(er,env(out(t,m,v),b),SP[m],on)
    np.savez(f'ev_{t}_{m}.npz',**r)
def valid():
    x=ref('Energize');er=env(x,BE['mid']);on=onsets(er,0);print('n',len(on))
    d=int(.02*SR)
    y=x.copy();y[d:]+=.6*x[:-d]
    rng=np.random.default_rng(0)
    for n,z in [('identity',x),('echo20ms',y),('-3dB',x*.708),('preecho20ms',np.vstack([x[:-d]+.4*x[d:],x[-d:]]))]:
        R=meas(er,env(z,BE['mid']),1,on);print(n,summ(R))
def summ(R):
    if len(R)<4: return f'n={len(R)}'
    tm=R[:,1]-np.median(R[:,1])
    return f'n={len(R):3} jit sd{tm.std():4.1f} max{abs(tm).max():3.0f} | pk<-2dB {np.mean(R[:,2]<-2)*100:3.0f}% | en med {np.median(R[:,3]):5.2f} sd{R[:,3].std():4.2f} | pre>.2 {np.mean(R[:,4]>.2)*100:3.0f}% | dbl>.25 {np.mean(R[:,5]>.25)*100:3.0f}%'
if __name__=='__main__':
    valid()
    with ProcessPoolExecutor(2) as p: list(p.map(job,[(t,m) for t in T for m in M]))
    for k in BE:
      for m in M:
        for t in T:
          d=np.load(f'ev_{t}_{m}.npz')
          for v in 'ABCDE': print(k,m,t[:5],v,summ(d[f'{v}_{k}']))
        for v in 'ABCDE':
          L=[d for t in T for d in [np.load(f'ev_{t}_{m}.npz')[f'{v}_{k}']] if len(d)>=4]
          for q in L: q[:,1]-=np.median(q[:,1])
          print('  ALL',k,m,v,summ(np.vstack(L)))
