import sys,os; sys.path.insert(0,'/tmp/coder'); os.chdir('/tmp/w')
import numpy as np, soundfile as sf, secrets, concurrent.futures as cf
from scipy.signal import resample_poly
import algs2; from algs import *; from mets import *
SRC=dict(rainbow='Rainbow in the Sky') if 1 else dict(equazion='Equazion 4',energize='Energize',stardust='Stardust'); SEC=dict(rainbow=10) if 1 else dict(equazion=27,energize=14,stardust=27); G0=10**(-5/20)
OUT='/mnt/project-files/master-tempo-listening/round 3 vocals/'; BL='/tmp/review4/audio/'
NM=['stock','option 2','planned','planned + spectral','rubberband']
def rb(x,r):
    from pedalboard import time_stretch
    return time_stretch(x.T.astype(np.float32),SR,stretch_factor=r,high_quality=True).T.astype(float)
def fd(c): n=len(c); return np.clip(c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None],-1,1)
def job(a):
    t,mode,let=a; x=load(f'in_{t}.raw'); on=merge(onsets(x)); low=[int(q[0]) for q in on if q[2]=='low']
    r,s,u,d,tag,bt={'+6':(1.06,'6',1,1,'+6%','tempo+6%'),'-8':(.92,'-8',1,1,'-8%','tempo-8%'),'up':(49/55,'-10.90909',49,55,'up 2 semitones','key_up2'),'down':(55/49,'12.244898',55,49,'down 2 semitones','key_down2')}[mode]
    row=[];lg=[]
    for i,f in enumerate((lambda:load(f'rend/st_{t}_{s}.raw')[:,::-1],lambda:wsola2(x,r,on,wp=10)[0],lambda:algs2.cand1(x,r),lambda:algs2.cand2(x,r),lambda:rb(x,r))):
        y=f(); T,C=timing(x,y,r,0,[int(q[0]) for q in on],90 if i==0 else 40); T=T[C>.8]; lag=int(np.median(T)*SR/1000); y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]*G0
        key=u!=d
        if key: z=resample_poly(y,u,d,axis=0); c=z[SR:41*SR]; e=z[SEC[t]*SR:(SEC[t]+12)*SR]
        else: a0=int(SR/r); c=y[a0:a0+int(41/r*SR)]; b=int(SEC[t]*SR/r); e=y[b:b+12*SR]
        sf.write(f'{BL}{SRC[t]}__{bt}__{let[i]}.wav',fd(c),SR,subtype='PCM_16'); row+=[fd(e),np.zeros((int(.8*SR),2))]; lg.append(f'{SRC[t]} {tag} {NM[i]} {len(c)/SR:.1f}s peak {abs(c).max():.3f} lag {lag/44.1:.1f} n {len(T)}')
        assert len(e)==12*SR
    sf.write(f'{OUT}{SRC[t]} {tag} - stock, option 2, planned, planned + spectral, Rubber Band.wav',np.concatenate(row[:-1]),SR,subtype='PCM_16')
    if mode=='up':
        sf.write(f'{BL}{SRC[t]}__reference_original.wav',fd(x[SR:42*SR]*G0),SR,subtype='PCM_16')
    return lg
if __name__=='__main__':
    [os.remove(OUT+f) for f in (os.listdir(OUT) if os.path.isdir(OUT) else []) if f.endswith('planned + spectral.wav')]; os.makedirs(OUT,exist_ok=True); os.makedirs(BL); os.makedirs('/tmp/review4/work'); L=list('ABCDE'); secrets.SystemRandom().shuffle(L); open('/tmp/w/key4.txt','w').write(str(dict(zip(NM,L))))
    with cf.ProcessPoolExecutor(4) as e:
        for l in e.map(job,[(t,m,L) for t in SRC for m in('+6','-8','up','down')]): print('\n'.join(l))
