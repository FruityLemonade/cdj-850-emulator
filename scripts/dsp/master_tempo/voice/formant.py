"""Voice (formant) correction for a key-shifted signal: moves the spectral envelope back, leaves the pitch.
fix(y, r): y stereo after the shift, r = pitch ratio (55/49 = up 2 semitones)."""
import numpy as np
from scipy.signal import resample_poly
SR=44100
def env(P,N,q,it):
    """smooth log envelope of power spectra P (frames x bins), 'true envelope' cepstral smoothing with q ms lifter"""
    L=np.log(P+1e-10*P.max()+1e-12)/2; n=int(q*SR/1000); w=np.zeros(N); w[:n]=.5+.5*np.cos(np.pi*np.arange(n)/n); w[-n+1:]=w[1:n][::-1]
    A=L; 
    for i in range(it+1):
        C=np.fft.irfft(A,N,axis=1)*w; V=np.fft.rfft(C,axis=1).real
        A=np.maximum(L,V)
    return V
def fix(y,r,N=1024,H=256,q=1.6,it=4,k=1.,lo=250,hi=8000,mx=9.,tau=15.,mode='all',level=0.,info=False):
    if y.ndim==1: y=np.stack([y,y],1)
    w=np.hanning(N+1)[:N]**.5; n=(len(y)-N)//H; idx=np.arange(n)[:,None]*H+np.arange(N)
    M=(y[:,0]+y[:,1])/2; S=(y[:,0]-y[:,1])/2; f=np.arange(N//2+1)*SR/N; out=np.zeros((len(y),2))
    FM=np.fft.rfft(M[idx]*w,axis=1); FS=np.fft.rfft(S[idx]*w,axis=1); P=abs(FM)**2+(abs(FS)**2 if mode=='all' else 0)
    E=env(P,N,q,it); b=np.arange(len(f))*r; i0=np.minimum(b.astype(int),len(f)-2); fr=np.minimum(b-i0,1); T=E[:,i0]*(1-fr)+E[:,i0+1]*fr
    G=np.clip((T-E)*20/np.log(10)*k,-mx,mx)
    up=np.clip(np.log2(np.maximum(f,1)/lo)*2+.5,0,1); dn=np.clip(np.log2(hi/np.maximum(f,1))*2+.5,0,1); G=G*up*dn
    if tau:
        a=np.exp(-H/SR*1000/tau); g=G[0].copy()
        for i in range(n): g=a*g+(1-a)*G[i]; G[i]=g
    if level:                                            # keep the loudness above 250 Hz, averaged over `level` ms
        v=(f>250)&(f<10000); a=np.exp(-H/SR*1000/level); p0=P[:,v].sum(1); p1=(P[:,v]*10**(G[:,v]/10)).sum(1); s0=s1=1e-9
        for i in range(n): s0=a*s0+p0[i]; s1=a*s1+p1[i]; G[i]-=up*dn*10*np.log10(s1/s0)
    g=10**(G/20)
    for F,sg in((FM*g,(1,1)),(FS*(g if mode=='all' else 1),(1,-1))):
        t=np.fft.irfft(F,N,axis=1)*w*H*2/N; o=np.zeros(len(y))
        for j in range(N//H): u=np.arange(j,n,N//H); s=np.zeros(len(y)); s[idx[u].ravel()]=t[u].ravel(); o+=s
        out[:,0]+=sg[0]*o; out[:,1]+=sg[1]*o
    return (out,G) if info else out
