import numpy as np, soundfile as sf, os
SR=44100; O='/mnt/project-files/master-tempo-listening/round 12 smooth notes/'; os.makedirs(O+'full 20 s clips',exist_ok=True); T=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust',rainbow='Rainbow in the Sky',vocals='Rainbow vocals')
def g(t,m,n):
    n='mix' if n=='new' else n; return np.load(next(f for f in (f'r{q}_{t}_{m}_{n}.npy' for q in (12,11,10,9,8)) if os.path.exists(f)))
def fd(c): n=len(c); return np.clip(c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None],-1,1)
C=[('vocals','tempo-42%',14,19.5,'Rainbow vocals -42 %'),('equazion','tempo-40%',14.5,19.9,'Equazion 4 -40 %')]
for i,(t,m,a,b,l) in enumerate(C,1):
    p=[]
    for _ in range(2):
        for n in('slim','split','new'): p+=[fd(g(t,m,n)[int(a*SR):int(b*SR)]),np.zeros((SR//2,2))]
    w=np.concatenate(p); assert abs(w).max()<1; sf.write(f'{O}{i+7} {l} - slim, round 10, smooth notes, played twice.wav',w,SR,subtype='PCM_16')
