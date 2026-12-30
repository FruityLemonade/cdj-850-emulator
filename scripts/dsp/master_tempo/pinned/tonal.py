"""Pinned with held notes taken out first: the steady, tonal part above the bass goes through one unbroken phase vocoder,
everything else (drums, noise, attacks) stays with the pinned splicing. Both parts add up to the original exactly at speed 1."""
from lock import *; import lock as L
from scipy.ndimage import median_filter
def split(x,N=2048,H=512,mt=17,mf=17,beta=2.,p=2.,top=22050.,fl=0.):
    w=np.hanning(N+1)[:-1]; Pd=N; xp=np.pad(x,((Pd,Pd+N),(0,0))); nf=(len(xp)-N)//H; ix=np.arange(nf)[:,None]*H+np.arange(N)
    S=[np.fft.rfft(xp[:,c][ix]*w,axis=1) for c in (0,1)]; M=np.sqrt(abs(S[0])**2+abs(S[1])**2)
    A=median_filter(M,(mt,1)); B=median_filter(M,(1,mf)); m=A**p/(A**p+(beta*B)**p+1e-12); fq=np.arange(N//2+1)*SR/N; m=m*np.clip((top*1.15-fq)/(top*.3)+.5,0,1);
    if fl: m=np.clip((m-fl)/(1-2*fl),0,1)
    o=np.zeros_like(xp); nm=np.zeros(len(xp))
    for c in (0,1):
        y=np.fft.irfft(S[c]*m,axis=1)*w
        for i in range(nf): o[i*H:i*H+N,c]+=y[i]
    for i in range(nf): nm[i*H:i*H+N]+=w*w
    return (o/np.maximum(nm,.1)[:,None])[Pd:Pd+len(x)]
def tlock(x,rate,sp={},tN=2048,tov=8,own=False,**kw):
    k={**DEF,**kw}; x=np.asarray(x,float); P=pins(x,k); T=[p[0]-16 for p in P]; n=int(len(x)/rate)-SR//2; MX,MY=tmap(T,rate,n,k['V']*G)
    lo,hi=bands(x,k['fc'],k['steep']); t=split(hi,**sp); r=hi-t; log=[]
    y=fill(r,T,rate,n,k['g'][1]*G,int(k['F'][1]*G),k['V']*G,Lm=k['Lm'],W=k['W'],slack=k['sl'],pen=k['pen'],log=log)
    LX,LY=(MX,MY) if own else (np.array([0.,n+4*SR]),np.array([0.,(n+4*SR)*rate]))
    y=y+pv(t,[],LX,LY,rate,n,tN,tov,0,int(8*G),0)
    ref=(np.array([q[0] for q in sorted(log)]),np.array([q[1] for q in sorted(log)]))
    own0=[a for a,p in zip(T,P) if 0 in p[1]]
    y=y+pv(lo,own0,MX,MY,rate,n,k['N'][0],k['ov'],k['g'][0]*G,int(k['F'][0]*G),k['V']*G,ref=ref,steer=k['steer'],sf=k['sf'],slo=k['slo'])
    if k['lev']:
        f=k['fc'][0]; h=firwin(1025,[f*.6,f*1.55],pass_zero=False,fs=SR); X=oaconvolve(x,h[:,None],mode='same',axes=0); Y=oaconvolve(y,h[:,None],mode='same',axes=0); Wn=int(k['lev']*G)
        ma=lambda e:np.convolve((e**2).sum(1),np.ones(Wn)/Wn,'same'); a=ma(X); b=ma(Y); q=np.clip(np.interp(np.arange(len(y)),MX,MY).astype(int),0,len(x)-1); g=np.clip(np.sqrt((a[q]+1e-8)/(b+1e-8)),.8,1.8); g=np.convolve(g,np.ones(400)/400,'same'); y=y+(g-1)[:,None]*Y
    return y
