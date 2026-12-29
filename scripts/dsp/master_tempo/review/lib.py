import sys; sys.path.insert(0,'/tmp/coder')
import numpy as np
from scipy import signal as S
from scipy.ndimage import maximum_filter1d
import soundfile as sf0
T=['Energize','Equazion 4','Stardust']; A='/tmp/coder/out/'; SR=44100
class sf:                       # npy-backed stand-in
  @staticmethod
  def read(f): return np.load(f.replace('.wav','.npy')).astype(float),SR
CO={'tempo+6%':1.06,'tempo-8%':.92,'key_up2':49/55,'key_down2':55/49}
def load(t,c,v):
  y,_=sf.read(f'{A}{t}__{c}__{v}.wav')
  if c=='key_up2': y=S.resample_poly(y,55,49,axis=0)
  if c=='key_down2': y=S.resample_poly(y,49,55,axis=0)
  return y,CO[c]
def ref(t,c): return sf.read(A+t+'__reference_original'+('_keyshift_section' if 'key' in c else '')+'.wav')[0]
def bp(x,lo,hi):
  if lo is None: s=S.butter(4,hi,'low',fs=SR,output='sos')
  elif hi is None: s=S.butter(4,lo,'high',fs=SR,output='sos')
  else: s=S.butter(3,[lo,hi],'band',fs=SR,output='sos')
  return S.sosfiltfilt(s,x,axis=0)
def env(x,ms):
  n=int(SR*ms/1000); return np.sqrt(np.maximum(S.oaconvolve(x*x,np.hanning(n+2)[1:-1]/np.hanning(n+2).sum(),'same'),1e-12))
