import numpy as np, soundfile as sf
from scipy.signal import butter,sosfiltfilt,resample_poly,stft
from scipy.ndimage import gaussian_filter1d
T=['Energize','Equazion 4','Rainbow in the Sky','Stardust']; M=['tempo+6%','tempo-8%','key_up2','key_down2']
SP={'tempo+6%':1.06,'tempo-8%':.92,'key_up2':49/55,'key_down2':55/49}
A='/tmp/review6/audio/'; SR=44100
def ref(t): return sf.read(A+t+'__reference_original.wav')[0]
def out(t,m,v):
    x=sf.read(A+f'{t}__{m}__{v}.wav')[0]
    # undo pitch change by resampling -> plain time-stretch with speed SP
    if m=='key_up2': x=resample_poly(x,55,49,axis=0)
    if m=='key_down2': x=resample_poly(x,49,55,axis=0)
    return x
B=[(30,150),(150,600),(600,2500),(2500,7000),(7000,15000)]
def bp(x,lo,hi): return sosfiltfilt(butter(4,[lo,hi],'band',fs=SR,output='sos'),x,axis=0)
