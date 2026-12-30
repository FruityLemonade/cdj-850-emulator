"""Round 6: slim key shifts without correction, corrected (centre only) and at half strength, lettered at random. Needs the .npy files of real.py."""
import numpy as np, soundfile as sf, secrets, os
SR=44100; G0=10**(-5/20); SRC=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust',rainbow='Rainbow in the Sky'); SEC=dict(equazion=18,energize=14,stardust=18,rainbow=10)
R='/tmp/review8/'; OUT='/mnt/project-files/master-tempo-listening/round 6 voices/'; os.makedirs(R+'audio'); os.makedirs(R+'work'); os.makedirs(OUT,exist_ok=True)
NM={'off':'without','q3mid':'corrected','q3half':'half strength'}; L=list('ABC'); secrets.SystemRandom().shuffle(L); K=dict(zip(NM,L)); open('/tmp/w/key8.txt','w').write(str({NM[k]:v for k,v in K.items()}))
def fd(c): n=len(c); return np.clip(c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None],-1,1)
for t in SRC:
    x=np.fromfile(f'/tmp/w/in_{t}.raw','<i2').reshape(-1,2)/32768*G0; sf.write(f'{R}audio/{SRC[t]}__reference_original.wav',fd(x[SR:32*SR]),SR,subtype='PCM_16'); s=(1+SEC[t])*SR
    for m in('up','down'):
        row=[fd(x[s:s+8*SR])]
        for k in NM:
            y=np.load(f'/tmp/fm/{t}_{m}_{k}.npy')*G0; sf.write(f'{R}audio/{SRC[t]}__key_{m}2__{K[k]}.wav',fd(y[SR:32*SR]),SR,subtype='PCM_16')
            if k!='q3half': row+=[np.zeros((int(.8*SR),2)),fd(y[s:s+8*SR])]
        sf.write(f'{OUT}{SRC[t]} {m} 2 semitones - original key, without, corrected.wav',np.concatenate(row),SR,subtype='PCM_16')
