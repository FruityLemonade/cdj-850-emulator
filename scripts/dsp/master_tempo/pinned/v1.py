from voice import *; from streak import streak; from lock import lock; import concurrent.futures as cf,sys
def strong(x,thr): return sorted(t-16 for d,h in zip([detect(x.sum(1)/2,250,2500,8,5,.07),detect(x.sum(1)/2,2500,None,6,4,.04)],thr) for t,v in d if v>=h)
def vp(x,r,thr=(13,15),N=2048,top=None,**kw):
    n=int(len(x)/r)-SR//2; T=strong(x,thr); T=[t for i,t in enumerate(T) if i==0 or t-T[i-1]>30*G]; MX,MY=tmap(T,r,n,25*G); lo,hi=bands(x,(350,),6.); return vpv(lo,[],MX,MY,r,n,4096,8,lev=False)+vpv(hi,T,MX,MY,r,n,N,8,int(2.5*G),66,25*G,**kw)
C=dict(slim=lambda x,r:slim(x,r),split=lambda x,r:lock(x,r,**KB),mix=lambda x,r:mix(x,r,thr=(.5,.6)),lev=lambda x,r:vp(x,r),st5=lambda x,r:vp(x,r,steer=5.),sy=lambda x,r:vp(x,r,sync=5.),sy5=lambda x,r:vp(x,r,sync=5.,steer=5.),sy15=lambda x,r:vp(x,r,sync=5.,steer=15.),sy40=lambda x,r:vp(x,r,sync=5.,steer=40.),N1s=lambda x,r:vp(x,r,N=1536,sync=5.,steer=15.))
def job(a):
    r,n=a; x=load('/tmp/w/in_rainbow.raw')[15*SR:22*SR]; y=C[n](x,r)[:int(len(x)/r)]; o=[]
    for lo,hi in((400,1000),(1000,2500),(2500,7000)): o+=list(streak(x,y,r,lo,hi)[:2])
    for lo,hi in((500,2500),(2500,7000),(7000,14000)): o.append(100*noisecorr(x,y,r,lo,hi))
    for lo,hi in((400,1000),(1000,2500),(2500,6000)): o.append(pulse(x,y,lo,hi))
    for b in((300,1000),(1000,2500),(4000,8000),(8000,15000)): o.append(10*np.log10((env(y,b)**2).mean()/(env(x,b)**2).mean()))
    return r,n,o+list(report(x,y,r)[9:17])
if __name__=='__main__':
    print('r name | streak mean,p95 x3 | ringing x3 (%) | pulse x3 | level x4 | err x5 | holes')
    with cf.ProcessPoolExecutor(4) as e:
        for r,n,o in e.map(job,[(r,n) for r in eval(sys.argv[1]) for n in C]): print(r,f'{n:5}',' '.join('%5.1f'%v for v in o),flush=True)
