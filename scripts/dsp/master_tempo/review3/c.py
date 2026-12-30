import soundfile as sf,numpy as np
from scipy import signal as S
from scipy.ndimage import maximum_filter1d
P='/tmp/review4/audio/Rainbow in the Sky__';sr=44100
ref,_=sf.read(P+'reference_original.wav')
CASES=['tempo+6%','tempo-8%','key_up2','key_down2']
SP={'tempo+6%':1.06,'tempo-8%':.92,'key_up2':49/55,'key_down2':55/49} # source sec per sec, after undoing pitch
def load(c,l):
    x,_=sf.read(P+c+'__'+l+'.wav')
    if c=='key_up2': x=S.resample_poly(x,55,49,axis=0)
    if c=='key_down2': x=S.resample_poly(x,49,55,axis=0)
    return x
def stft_at(x,cent,n,win='hann'):
    w=S.get_window(win,n);o=np.zeros((len(cent),n//2+1),complex)
    p=np.pad(x,(n,n))
    for i,c in enumerate(cent):
        a=int(round(c))+n-n//2;o[i]=np.fft.rfft(np.fft.ifftshift(p[a:a+n]*w))
    return o/w.sum()
