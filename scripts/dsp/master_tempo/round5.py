"""Round 5: planned, slim (main_cpu/) and stock, lettered at random. Slim is /tmp/slim/c_<track>_<mode>.raw from cmp.sh."""
import sys,os; sys.path.insert(0,'/tmp/coder'); os.chdir('/tmp/w')
import numpy as np, soundfile as sf, secrets, concurrent.futures as cf
from scipy.signal import resample_poly
from algs import *; from mets import *
SRC=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust',rainbow='Rainbow in the Sky'); SEC=dict(equazion=27,energize=14,stardust=27,rainbow=10); G0=10**(-5/20)
OUT='/mnt/project-files/master-tempo-listening/round 5 slim/'; R='/tmp/review7/'; BL=R+'audio/'; NM=['planned','slim','stock']
def fd(c): n=len(c); return np.clip(c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None],-1,1)
def job(a):
    t,mode,let=a; x=load(f'in_{t}.raw'); at=[int(q[0]) for q in merge(onsets(x))]
    r,s,k,u,d,tag,bt={'+6':(1.06,'6','p6',1,1,'+6%','tempo+6%'),'-8':(.92,'-8','m8',1,1,'-8%','tempo-8%'),'up':(49/55,'-10.90909','up',49,55,'up 2 semitones','key_up2'),'down':(55/49,'12.244898','down',55,49,'down 2 semitones','key_down2')}[mode]
    row=[];lg=[]
    for i,f in enumerate((lambda:load(f'/tmp/slim/ref_{t}_{k}.raw'),lambda:load(f'/tmp/slim/c_{t}_{k}.raw'),lambda:load(f'rend/st_{t}_{s}.raw')[:,::-1])):
        y=f(); T,C=timing(x,y,r,0,at,90 if i==2 else 40); lag=int(np.median(T[C>.8])*SR/1000); y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]*G0
        if u!=d: z=resample_poly(y,u,d,axis=0); c=z[SR:41*SR]; e=z[SEC[t]*SR:(SEC[t]+12)*SR]
        else: a0=int(SR/r); c=y[a0:a0+int(41/r*SR)]; q=int(SEC[t]*SR/r); e=y[q:q+12*SR]
        assert len(e)==12*SR and len(c)>38*SR
        sf.write(f'{BL}{SRC[t]}__{bt}__{let[i]}.wav',fd(c),SR,subtype='PCM_16'); row+=[fd(e),np.zeros((int(.8*SR),2))] if i<2 else []
        lg.append(f'{SRC[t]} {tag} {NM[i]} {len(c)/SR:.1f}s lag {lag/44.1:.0f}')
    sf.write(f'{OUT}{SRC[t]} {tag} - planned, slim.wav',np.concatenate(row[:-1]),SR,subtype='PCM_16')
    if mode=='up': sf.write(f'{BL}{SRC[t]}__reference_original.wav',fd(x[SR:42*SR]*G0),SR,subtype='PCM_16')
    return lg
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); os.makedirs(BL); os.makedirs(R+'work'); L=list('ABC'); secrets.SystemRandom().shuffle(L); open('/tmp/w/key7.txt','w').write(str(dict(zip(NM,L))))
    with cf.ProcessPoolExecutor(4) as e:
        for l in e.map(job,[(t,m,L) for t in SRC for m in('+6','-8','up','down')]): print(' | '.join(l))
