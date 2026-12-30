"""Held notes in the vocal break of Rainbow in the Sky at -42 %, same kind of picture as the CDJ-800MK2 developer's."""
import numpy as np, soundfile as sf, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, sys
from streak import st,streak
A,B=float(sys.argv[1]),float(sys.argv[2]); ref,_=sf.read('/tmp/review14/audio/Rainbow vocals__reference_original.wav'); SR=44100
P=[('Original, stretched picture only',ref,A*.58,B*.58)]+[(n,np.load(f'r{12 if k=="mix" else 11}_vocals_tempo-42%_{k}.npy'),A,B) for k,n in (('stock','Stock Master Tempo'),('slim','Slim'),('split','New, round 10'),('mix','New, today: smooth notes'))]
f,a=plt.subplots(5,1,figsize=(11,13),facecolor='#fcfcfb')
for x,(n,y,s,e) in zip(a,P):
    m=y.mean(1); at=np.linspace(s*SR,e*SR,1400); at=np.clip(at,1024,len(m)-1024); w=np.hanning(2048); S=np.array([20*np.log10(abs(np.fft.rfft(m[int(q)-1024:int(q)+1024]*w))+1e-6) for q in at]).T[:233]
    x.imshow(S,origin='lower',aspect='auto',extent=(A,B,0,5),cmap='Blues_r',vmin=S.max()-65,vmax=S.max()-5); x.set_title(n,loc='left',fontsize=12,color='#191919'); x.set_ylabel('kHz',color='#666666'); x.tick_params(colors='#666666',length=0)
    for q in x.spines.values(): q.set_visible(False)
a[-1].set_xlabel('seconds in the slowed-down clip',color='#666666'); f.suptitle('Rainbow in the Sky, vocal break at -42 %: vertical streaks are splices in the notes',x=.01,ha='left',fontsize=14,color='#191919'); f.tight_layout(); f.savefig('specs.png',dpi=110)
for n,y,_,_ in P[1:]: print(n,streak(ref,y[:int(20*SR)],.58))
