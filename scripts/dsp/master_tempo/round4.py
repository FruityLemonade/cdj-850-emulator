import sys,os; sys.path.insert(0,'/tmp/coder'); os.chdir('/tmp/w')
import numpy as np, soundfile as sf, secrets, concurrent.futures as cf
from scipy.signal import resample_poly
import algs2; from algs import *; from mets import *
SRC=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust',rainbow='Rainbow in the Sky'); SEC=dict(equazion=27,energize=14,stardust=27,rainbow=10); G0=10**(-5/20)
OUT='/mnt/project-files/master-tempo-listening/round 4 bass apart/'; BL='/tmp/review6/audio/'; NM=['stock','planned','bass apart','option 2','planned + spectral']
def fd(c): n=len(c); return np.clip(c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None],-1,1)
def job(a):
    t,mode,let=a; x=load(f'in_{t}.raw'); on=merge(onsets(x))
    r,s,b,u,d,tag,bt={'+6':(1.06,'6','1.06',1,1,'+6%','tempo+6%'),'-8':(.92,'-8','0.92',1,1,'-8%','tempo-8%'),'up':(49/55,'-10.90909','0.890909',49,55,'up 2 semitones','key_up2'),'down':(55/49,'12.244898','1.122449',55,49,'down 2 semitones','key_down2')}[mode]
    row=[];lg=[]
    at=[int(q[0]) for q in on]
    for i,f in enumerate((lambda:load(f'rend/st_{t}_{s}.raw')[:,::-1],lambda:algs2.cand1(x,r),lambda:load(f'/tmp/ba/{t}_{b}.raw'),lambda:wsola2(x,r,on,wp=10)[0],lambda:algs2.cand2(x,r))):
        y=f(); T,C=timing(x,y,r,0,at,90 if i in(0,2) else 40); T2=T[C>.8]; lag=int(np.median(T2)*SR/1000); D=dist(x,y[:len(y)],r,lag); W=T2-np.median(T2); J=np.percentile(abs(W),90); y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]*G0
        n0=SR if u==d else SR
        if u!=d: z=resample_poly(y,u,d,axis=0); c=z[SR:41*SR]; e=z[SEC[t]*SR:(SEC[t]+12)*SR]
        else: a0=int(SR/r); c=y[a0:a0+int(41/r*SR)]; q=int(SEC[t]*SR/r); e=y[q:q+12*SR]
        assert len(e)==12*SR
        sf.write(f'{BL}{SRC[t]}__{bt}__{let[i]}.wav',fd(c),SR,subtype='PCM_16'); row+=[fd(e),np.zeros((int(.8*SR),2))] if i<3 else []
        lg.append(f'{SRC[t]:18} {tag:17} {NM[i]:11} {len(c)/SR:.1f}s err '+' '.join('%6.1f'%v for v in D)+f' | attack match {C.mean():.3f} off p90 {J:.1f} ms | peak {abs(c).max():.2f} lag {lag/44.1:.0f}')
    sf.write(f'{OUT}{SRC[t]} {tag} - stock, planned, bass apart.wav',np.concatenate(row[:-1]),SR,subtype='PCM_16')
    if mode=='up': sf.write(f'{BL}{SRC[t]}__reference_original.wav',fd(x[SR:42*SR]*G0),SR,subtype='PCM_16')
    return lg
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); os.makedirs(BL); os.makedirs('/tmp/review6/work'); L=list('ABCDE'); secrets.SystemRandom().shuffle(L); open('/tmp/w/key6.txt','w').write(str(dict(zip(NM,L))))
    with cf.ProcessPoolExecutor(4) as e:
        for l in e.map(job,[(t,m,L) for t in SRC for m in('+6','-8','up','down')]): print('\n'.join(l))
