from ev import *; from lock import lock; from streak import streak; from scipy.signal import resample_poly; import concurrent.futures as cf, sys
B=dict(how=('pv','fill'),fc=(350,),N=(4096,512),g=(10.,2.5),F=(8.,1.5),ov=8,sl=5.,steer=20.,lev=25.,slo=3.,th=(5,5,4),rel=(.08,.07,.04))
S=dict(B,how=('pv','pv','fill'),fc=(350,7000),N=(4096,2048,512),g=(10.,2.5,2.5),F=(8.,1.5,1.5),steer=0.,slo=0.,msteer=0.,allhi=True,steep=6.,jit=.5,th=(5,8,4),rel=(.08,.15,.04))
C=dict(slim=None,split=B,smooth=S,t3500=dict(S,fc=(350,3500)),t2000=dict(S,fc=(350,2000)),t1200=dict(S,fc=(350,1200)),t2000b=dict(S,fc=(350,2000),steer=20.,slo=3.,msteer=5.))
def rough(z,f):   # 40-90 Hz modulation of the band envelope
    e=env(z,f); m=e-np.convolve(e,np.ones(200)/200,'same'); s=np.abs(np.fft.rfft(m*np.hanning(len(m))))**2; q=np.fft.rfftfreq(len(m),1/2004.5); return s[(q>40)&(q<90)].sum()/s[(q>3)&(q<20)].sum()
def job(a):
    r,n=a; x=load('/tmp/w/in_rainbow.raw')[15*SR:15*SR+int(9*SR*max(r,.8))]; k=C[n]; y=(slim(x,r) if k is None else lock(x,r,**k))[:int(len(x)/r)]; o=[]
    for lo,hi in((400,1000),(1000,2500),(2500,7000)): o+=list(streak(x,y,r,lo,hi)[:2])
    for b in((300,1000),(1000,2500),(4000,8000),(8000,15000)): o.append(10*np.log10((env(y,b)**2).mean()/(env(x,b)**2).mean()))
    return r,n,o,report(x,y,r)[9:17]
if __name__=='__main__':
    print('r name | streak mean,p95 in .4-1k, 1-2.5k, 2.5-7k (0 best) | level .3-1k 1-2.5k 4-8k 8-15k | err x5 holes')
    with cf.ProcessPoolExecutor(4) as e:
        for r,n,o,z in e.map(job,[(r,n) for r in (.58,1.16) for n in C]): print(r,f'{n:7}',' '.join('%5.1f'%v for v in o),'|',' '.join('%6.2f'%v for v in z))
