import numpy as np, soundfile as sf, os
SR=44100; O='/mnt/project-files/master-tempo-listening/round 13 voices without metal/'; os.makedirs(O,exist_ok=True)
def fd(c): n=len(c); return c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None]
for i,(t,m,a,b,l) in enumerate([('vocals','tempo-42%',14,19.5,'Rainbow vocals -42 %'),('vocals','tempo-16%',2,8,'Rainbow vocals -16 %'),('vocals','key_up2',2,8,'Rainbow vocals up 2 semitones'),('vocals','key_down2',8,14,'Rainbow vocals down 2 semitones'),('rainbow','tempo-16%',2,8,'Rainbow start with drums -16 %')],1):
    p=[]
    for _ in range(2):
        for n in('mix','steady','pulse'): p+=[fd(np.load(f'r13_{t}_{m}_{n}.npy')[int(a*SR):int(b*SR)]),np.zeros((SR//2,2))]
    w=np.concatenate(p); assert abs(w).max()<1; sf.write(f'{O}{i} {l} - smooth from round 12, new A, new B, played twice.wav',w,SR,subtype='PCM_16')
