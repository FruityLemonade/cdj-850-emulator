import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfiltfilt
from scipy.fft import rfft,irfft,next_fast_len
SR=44100
TR=['Equazion 4','Energize','Stardust','Rainbow in the Sky']; MO=['tempo+6%','tempo-8%','key_up2','key_down2']
SPD={'tempo+6%':1.06,'tempo-8%':.92,'key_up2':49/55,'key_down2':55/49}
def load(t,m,v):
    x,_=sf.read(f'/tmp/review7/audio/{t}__{m}__{v}.wav')
    if m=='key_up2': x=resample_poly(x,55,49,axis=0)
    if m=='key_down2': x=resample_poly(x,49,55,axis=0)
    return x
def ref(t): return sf.read(f'/tmp/review7/audio/{t}__reference_original.wav')[0]
def bp(x,lo,hi):
    if lo: x=sosfiltfilt(butter(4,lo,'high',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfiltfilt(butter(4,hi,'low',fs=SR,output='sos'),x,axis=0)
    return x
def track(y,r,spd,W,H,D):
    """for windows of y centred c, best lag d (|d|<=D) st y[c+k]~r[c*spd+d+k]; returns c,lag,ncc,gain,resid"""
    out=[]
    n=next_fast_len(2*W+2*D+16)
    for c in range(W+D,len(y)-W-D,H):
        rc=int(round(c*spd)); a=rc-W//2-D; b=rc+W//2+D
        if a<0 or b>len(r): continue
        s=y[c-W//2:c+W//2]; R=r[a:b]
        cc=irfft(rfft(R,n,axis=0)*np.conj(rfft(s,n,axis=0)),n,axis=0)[:2*D+1].sum(1)
        e=np.r_[0,np.cumsum((R**2).sum(1))]; E=e[W:]-e[:-W]; E=E[:2*D+1]
        es=(s**2).sum(); nc=cc[:len(E)]/np.sqrt(E*es+1e-9)
        k=int(np.argmax(nc)); out.append((c,k-D,nc[k],es,E[k]))
    return np.array(out)
