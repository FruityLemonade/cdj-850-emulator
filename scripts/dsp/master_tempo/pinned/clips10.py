import numpy as np, soundfile as sf, os
SR=44100; O='/mnt/project-files/master-tempo-listening/round 10 pinned, second version/'; os.makedirs(O+'full 20 s clips',exist_ok=True); T=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust',rainbow='Rainbow in the Sky',vocals='Rainbow vocals')
def g(t,m,n):
    n='split' if n=='new' else n; return np.load(next(f for f in (f'r{q}_{t}_{m}_{n}.npy' for q in (10,9,8)) if os.path.exists(f)))
def fd(c): n=len(c); return np.clip(c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None],-1,1)
C=[('energize','tempo-16%',1,7,'Energize -16 %'),('equazion','tempo-40%',1.5,7.5,'Equazion 4 -40 %'),('energize','tempo+50%',5,10,'Energize +50 %'),('equazion','key_up2',1,7,'Equazion 4 up 2 semitones'),('stardust','key_down2',4,10,'Stardust down 2 semitones'),('rainbow','tempo+16%',13,19,'Rainbow vocals +16 %'),('vocals','tempo-40%',3,10,'Rainbow vocals -40 %')]
for i,(t,m,a,b,l) in enumerate(C,1):
    p=[]
    for _ in range(2):
        for n in('stock','slim','new'): p+=[fd(g(t,m,n)[int(a*SR):int(b*SR)]),np.zeros((SR//2,2))]
    w=np.concatenate(p); assert abs(w).max()<1; sf.write(f'{O}{i} {l} - stock, slim, new, played twice.wav',w,SR,subtype='PCM_16')
for t in T:
    for m in ('tempo-16%','tempo+16%','tempo-40%','tempo+50%','key_up2','key_down2') if t!='vocals' else ('tempo-40%',):
        for n in('stock','slim','new'): sf.write(f'{O}full 20 s clips/{T[t]} {m.replace("tempo","").replace("key_up2","up 2 semitones").replace("key_down2","down 2 semitones")} - {n}.wav',fd(g(t,m,n)),SR,subtype='PCM_16')
