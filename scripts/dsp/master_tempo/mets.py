import numpy as np
from ts import *
BANDS=((30,150),(150,600),(600,3000),(3000,14000))
def _stft(m,c,N):
    w=np.hanning(N); q=np.arange(N)-N//2; return np.abs(np.fft.rfft(m[(c[:,None]+q)]*w,axis=1))
def dist(x,y,rate,lag):
    """dB: spectral magnitude error of y vs the source at the matching time. lag: output delay (frames)"""
    r=[]
    for N,b in((8192,(0,1,2)),(1024,(2,3))):
        co=np.arange(SR*2,min(len(y),int(len(x)/rate))-SR,3000); cs=((co-lag)*rate).round().astype(int)
        E=0
        A=_stft(y.sum(1),co,N);f=np.fft.rfftfreq(N,1/SR)
        # source position may legitimately be off by a few ms: best of small offsets per frame, per band
        Bs=[_stft(x.sum(1),cs+int(d*SR/1000),N) for d in(-12,-6,0,6,12)]
        for j in b:
            s=(f>=BANDS[j][0])&(f<BANDS[j][1]); e=np.min([((A[:,s]-B[:,s])**2).sum(1) for B in Bs],0); E=(Bs[2][:,s]**2).sum(1); g=E>E.max()*1e-4
            r.append(10*np.log10(e[g].sum()/E[g].sum()))
    return r
def timing(x,y,rate,lag,on,rng=30):
    """offset (ms) of every attack from its ideal place, by matching 5+25 ms of the source; and how well it matches"""
    G=SR/1000; out=[];cc=[]
    mx=x.sum(1);my=y.sum(1); a,b=int(5*G),int(25*G); R=int(rng*G)
    for t in on:
        to=int(t/rate+lag)
        if t<a+SR or to-a-R<0 or to+b+R>len(my): continue
        s=mx[t-a:t+b]; z=my[to-a-R:to+b+R]; c=np.correlate(z,s,'valid'); E=np.convolve(z*z,np.ones(len(s)),'valid'); r=c/np.sqrt(E*(s@s)+1e-12); k=r.argmax(); out.append((k-R)/G); cc.append(r[k])
    return np.array(out),np.array(cc)
def level(x,y):
    o=[]
    for lo,hi in BANDS:
        s=butter(3,[lo,hi],'band',fs=SR,output='sos'); f=lambda v:np.sqrt((sosfilt(s,v[SR:-SR].sum(1))**2).mean()); o.append(20*np.log10(f(y)/f(x)))
    return o
