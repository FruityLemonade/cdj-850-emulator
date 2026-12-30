import sys,os; sys.path.insert(0,'/tmp/x'); sys.path.insert(0,'/tmp/coder'); sys.path.insert(0,'/tmp/w')
import numpy as np, subprocess
from mets import dist,SR; from ts import load
from scipy.signal import butter,sosfiltfilt
from lock import detect
def env(x,b):
    e=sosfiltfilt(butter(3,b,'band',fs=SR,output='sos'),x.sum(1))**2; c=np.cumsum(np.pad(e,(1,0))); return np.sqrt((c[88:]-c[:-88])/88)[::22]   # 2 ms, every .5 ms
def hits(x,y,r,b,lag=None,ret=False,det=None):
    """each source hit against the output around its ideal time: offset (ms), likeness, extra energy just before, rise"""
    m=x.sum(1)/2; T=[t for t,_ in (det or detect(m,b[0] if b[0]>200 else None,b[1] if b[1]<9000 else None,8,8,.15,60))]; X,Y=env(x,b),env(y,b); O=[];pre=[];q=[];cur=[]
    for t in T:
        i=t/22; o=t/r/22+(lag or 0)*2
        if i<200 or o<300 or o+300>len(Y) or i+200>len(X): continue
        s=X[int(i)-16:int(i)+50]; best=-1
        for d in range(-50,51):
            z=Y[int(o)+d-16:int(o)+d+50]; c=(s@z)/np.sqrt((s@s)*(z@z)+1e-15)
            if c>best: best=c;k=d
        O.append(k/2); q.append(best); p=s.max(); z=Y[int(o)-50:int(o)+80]; cur.append(z/p)
        a=X[int(i)-60:int(i)-6].max()/p; pre.append(max(0,Y[int(o)-50+k:int(o)-8+k].max()/p-a))
    O=np.array(O); q=np.array(q); 
    if ret: return np.array(cur)
    
    if not len(O): return 0,np.nan,np.nan,np.nan,np.nan,np.nan
    M=np.median(O); return len(O),M,np.percentile(abs(O-M),90),O.std(),q.mean(),(np.array(pre)>.3).mean()*100
def holes(x,y,r,lag=0):
    o=[]
    for b in((40,120),(120,500),(500,1200),(1200,4000),(5000,14000)):
        X,Y=env(x,b)**2,env(y,b)**2; w=5 if b[0]>300 else 25; k=np.ones(w)/w; X=np.convolve(X,k,'same');Y=np.convolve(Y,k,'same'); i=np.arange(1500,min(len(Y),int(len(X)/r))-1500); j=((i-lag*2)*r).astype(int); W=30
        from scipy.ndimage import minimum_filter1d,maximum_filter1d
        lo=minimum_filter1d(X,2*W+1)[j]; hi=maximum_filter1d(X,2*W+1)[j]; ok=X[j]>X.max()*1e-3; o+=[(Y[i]<lo/2)[ok].mean()*100,(Y[i]>hi*2)[ok].mean()*100]
    return o
def rb(x,r):
    from pedalboard import time_stretch
    return time_stretch(x.T.astype(np.float32),SR,stretch_factor=r,high_quality=True).T.astype(float)
def sig(x,r):
    from python_stretch import Signalsmith
    s=Signalsmith.Stretch(); s.preset(2,SR); s.setTimeFactor(r); return s.process(x.T.astype(np.float32)).T.astype(float)
def bun(x,r):
    from bungee_python import bungee
    b=bungee.Bungee(sample_rate=SR,channels=2); b.set_speed(r); return np.asarray(b.process(x.astype(np.float32))).astype(float)
def slim(x,r,exe='/tmp/slim/planned'):
    f=f'/tmp/x/tmp_{os.getpid()}'; np.clip(np.round(x*32768),-32768,32767).astype('<i2').tofile(f); subprocess.run([exe,repr(r),f,f+'o'],stderr=subprocess.DEVNULL); return load(f+'o')
def stock(t,r):
    f=f'/tmp/x/st_{t}_{round((r-1)*100)}.raw'
    if not os.path.exists(f): subprocess.run(['./run.sh','seg',str(round((r-1)*100,6)),f'in_{t}.raw',f,'20'],cwd='/tmp/w',capture_output=True)
    return load(f)[:,::-1]
def report(x,y,r):
    y=y[:int(len(x)/r)]; h=hits(x,y,r,(5000,14000)); k=hits(x,y,r,(40,160)); s=hits(x,y,r,(1000,4000)); lag=np.nan_to_num(np.nanmedian([h[1],s[1]])); d=dist(x,y,r,int(lag*44.1)); H=holes(x,y,r,lag)
    X_,Y_=env(x,(270,450)),env(y,(270,450)); i_=np.arange(2000,min(len(Y_),int(len(X_)/r))-2000); dip=10*np.log10((Y_[i_]**2).mean()/(X_[(i_*r).astype(int)]**2).mean()); pk=20*np.log10(abs(y).max()/abs(x).max())
    return [dip,pk,h[2],h[4],h[5],s[2],s[5],k[2],k[5],*d,sum(H[0:4:2])/2,sum(H[4::2])/3,sum(H[1::2])/5]
HD='level 270-450, peak growth | hat: p90 ms, likeness, extra% | mid: p90, extra% | kick: p90, extra% | err x5 | holes low, high %, bumps %'
