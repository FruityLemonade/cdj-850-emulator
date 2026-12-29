import numpy as np, soundfile as sf
from scipy import signal as S
from fractions import Fraction
SR=44100; A='/tmp/review3/audio/'
TR=['Energize','Equazion 4','Stardust']; CD={'tempo+6%':1.06,'tempo-8%':.92,'key_up2':49/55,'key_down2':55/49}
def naive(x,s,kind):
    n=int(len(x)/s)
    if kind=='PV':  # plain vocoder 4096/1024
        N=4096;H=1024;w=np.hanning(N+1)[:N];out=np.zeros((n+N*2,2));T=np.arange(0,(n)//H);k=2*np.pi*np.arange(N//2+1)*H/N
        for c in range(2):
            p=np.pad(x[:,c],(N,N*2));ph=None
            for i in T:
                a=int(i*H*s)+N-N//2; X=np.fft.rfft(p[a:a+N]*w);Y=np.fft.rfft(p[a-H:a-H+N]*w)
                d=np.angle(X)-np.angle(Y)-k;d-=2*np.pi*np.round(d/2/np.pi)
                ph=np.angle(X) if ph is None else ph+k+d
                out[i*H:i*H+N,c]+=np.fft.irfft(abs(X)*np.exp(1j*ph))*w/1.5
        return out[N//2:N//2+n]
    if kind=='OLA': # wsola 60ms
        N=2646;H=N//2;w=np.hanning(N+1)[:N,None];out=np.zeros((n+2*N,2));p=np.pad(x,((N,3*N),(0,0)));prev=None;R=600
        for i in range(n//H):
            a=int(i*H*s)+N
            if prev is not None:
                t=p[prev+H:prev+H+N].mean(1);c=S.correlate(p[a-R:a+R+N].mean(1),t,'valid');a=a-R+int(np.argmax(c))
            out[i*H:i*H+N]+=p[a:a+N]*w;prev=a
        return np.roll(out[:n],0,0)
def load(t,c,v):
    k=c.startswith('key'); r=sf.read(A+t+('__reference_original_keyshift_section.wav' if k else '__reference_original.wav'))[0]
    if v in('PV','OLA'): return r,naive(r,CD[c],v)
    y=sf.read(A+f'{t}__{c}__{v}.wav')[0]
    if k:
        f=Fraction(CD[c]).limit_denominator(100)  # y resampled: len*1/s
        y=S.resample_poly(y,f.denominator,f.numerator,axis=0)
    return r,y
def bp(x,lo,hi):
    sos=S.butter(4,[lo,hi],'band',fs=SR,output='sos') if lo else S.butter(4,hi,fs=SR,output='sos')
    return S.sosfiltfilt(sos,x,axis=0)
def env(x,ms):
    """rms envelope at 1 kHz, gaussian sigma=ms"""
    e=(x**2).sum(1) if x.ndim>1 else x**2
    e=np.add.reduceat(e,np.arange(0,len(e),44.1).astype(int))/44.1
    from scipy.ndimage import gaussian_filter1d as g
    return np.sqrt(g(e,ms)+1e-12)
