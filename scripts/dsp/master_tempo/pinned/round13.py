"""Round 13: voices without the metallic sound. steady and pulse (blend.py) against the version Julius heard (mix), round 10 (split) and slim."""
from ev import *; from mix import mix; from lock import lock; from blend import blend; import soundfile as sf, secrets, concurrent.futures as cf, ast, sys
from round8 import MD,fd,G0; from scipy.signal import resample_poly; from mix import KB
MD['tempo-42%']=(.58,1,1); R='/tmp/review15/'; KF='/tmp/w/key15.txt'; F=dict(steady=lambda x,r:blend(x,r),pulse=lambda x,r:blend(x,r,opt=dict(sync=5.,steer=15.)),mix=lambda x,r:mix(x,r,thr=(.5,.6)),split=lambda x,r:lock(x,r,**KB),slim=lambda x,r:slim(x,r)); NM=list(F)
J=[('vocals',m) for m in ('tempo-42%','tempo-16%','tempo+16%','tempo+50%','key_up2','key_down2')]+[('rainbow',m) for m in ('tempo-16%','tempo+16%','tempo-40%')]+[('stardust',m) for m in ('tempo-40%','key_down2')]; NAME=dict(vocals='Rainbow vocals',rainbow='Rainbow start',stardust='Stardust'); OFF=dict(vocals=13,rainbow=0,stardust=14)
def one(a):
    t,m,n,K=a; r,u,d=MD[m]; x=load(f"/tmp/w/in_{'rainbow' if t=='vocals' else t}.raw")[OFF[t]*SR:]; ref=x; x=x[:int(SR*min(46,24*max(r,1)))]; y=F[n](x,r)
    X,Y=env(x,(200,8000)),env(y,(200,8000)); k=np.arange(4000,30000); W=X[np.clip((k*r).astype(int),0,len(X)-1)]; W=W-W.mean(); z=lambda q:Y[np.clip(k+q,0,len(Y)-1)]; best=max(range(-400,401,2),key=lambda q:np.dot(W,z(q))/np.linalg.norm(z(q)-z(q).mean())); lag=best*22
    y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]; y=resample_poly(y,u,d,axis=0) if u!=d else y; a0=int(SR/(r if u==d else 1)); c=y[a0:a0+20*SR]*G0; assert len(c)==20*SR,(a,len(c))
    np.save(f'/tmp/x/r13_{t}_{m}_{n}.npy',c.astype(np.float32)); sf.write(f'{R}audio/{NAME[t]}__{m}__{K[n]}.wav',fd(c),SR,subtype='PCM_16')
    if n=='steady': sf.write(f'{R}audio/{NAME[t]}__reference_original.wav',fd(ref[SR:32*SR]*G0),SR,subtype='PCM_16')
    return t,m,n,'lag',round(lag/44.1),'pk',round(float(abs(c).max()),2)
if __name__=='__main__':
    import shutil; shutil.rmtree(R+'audio',ignore_errors=True); os.makedirs(R+'audio'); os.makedirs(R+'work',exist_ok=True); L=list('ABCDE'); secrets.SystemRandom().shuffle(L); K=dict(zip(NM,L)); open(KF,'w').write(str(K))
    with cf.ProcessPoolExecutor(4) as e:
        for o in e.map(one,[(t,m,n,K) for t,m in J for n in NM]): print(*o,flush=True)
