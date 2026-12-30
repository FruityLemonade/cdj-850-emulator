import soundfile as sf,glob,numpy as np
from scipy import signal as S
for f in sorted(glob.glob('/tmp/review4/audio/*.wav')):
    x,sr=sf.read(f);m=x.mean(1);s=(x[:,0]-x[:,1])/2
    w,P=S.welch(m,sr,nperseg=4096);b=[(20,150),(150,1000),(1000,4000),(4000,10000),(10000,20000)]
    e=[10*np.log10(P[(w>=a)&(w<c)].sum()) for a,c in b]
    print(f.split('__')[-1][:-4].ljust(18),sr,round(len(x)/sr,3),'pk%.3f rms%.2f side/mid%.2f corr%.3f'%(abs(x).max(),20*np.log10(x.std()),20*np.log10(s.std()/m.std()),np.corrcoef(x.T)[0,1]),np.round(e,1))
