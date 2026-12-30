"""Review set for the final mix: final (round 14) against steady (A), split (round 10) and stock."""
from ev import *; import lock as L; from lock import lock; from mix import KB; from blend import blend; import soundfile as sf, secrets, concurrent.futures as cf, ast; from round8 import MD,fd,G0; from scipy.signal import resample_poly
MD['tempo-42%']=(.58,1,1); R='/tmp/review16/'; NM=['final','steady','split','stock']; NAME=dict(vocals='Rainbow vocals',rainbow='Rainbow start',stardust='Stardust',equazion='Equazion 4',energize='Energize'); OFF=dict(vocals=13,stardust=14)
J=[('vocals',m) for m in ('tempo-42%','tempo-16%','tempo+16%','key_up2','key_down2')]+[('rainbow',m) for m in ('tempo-16%','tempo-40%')]+[('stardust','key_down2'),('stardust','tempo-40%')]+[(t,m) for t in ('equazion','energize') for m in ('tempo-40%','tempo+16%','key_down2')]
def one(a):
    t,m,n,K=a; r,u,d=MD[m]; ref=load(f"/tmp/w/in_{'rainbow' if t=='vocals' else t}.raw")[OFF.get(t,0)*SR:]; x=ref[:int(SR*min(46,17*max(r,1)))]; f=f'/tmp/x/r13_{t}_{m}_{n}.npy'; D=14
    if n in('steady','split') and os.path.exists(f): c=np.load(f)[:D*SR]
    else:
        if n=='final': L.FAST[0]=1; y=blend(x,r,cons=7,ov=4)
        elif n=='stock':
            g=f'/tmp/x/s16_{t}_{m}'; (np.clip(x[:,::-1],-1,1)*32767).astype('<i2').tofile(f'/tmp/w/in_{t}_{m}.raw'); subprocess.run(['./run.sh','seg',str(round((r-1)*100,6)),f'in_{t}_{m}.raw',g,str(int(len(x)/SR/r)-1)],cwd='/tmp/w',capture_output=True); y=load(g)[:,::-1]
        else: L.FAST[0]=0; y=lock(x,r,**KB)
        X,Y=env(x,(200,8000)),env(y,(200,8000)); k=np.arange(500,min(int(len(X)/r),len(Y))-500); W=X[(k*r).astype(int)]; W=W-W.mean(); z=lambda q:Y[np.clip(k+q,0,len(Y)-1)]; q=max(range(-400,401,2),key=lambda q:np.dot(W,z(q))/np.linalg.norm(z(q)-z(q).mean())); y=np.pad(y,((max(0,-q*22),0),(0,0)))[max(0,q*22):]; y=resample_poly(y,u,d,axis=0) if u!=d else y; a0=int(SR/(r if u==d else 1)); c=y[a0:a0+D*SR]*G0; assert len(c)==D*SR,(a,len(c)/SR)
    sf.write(f'{R}audio/{NAME[t]}__{m}__{K[n]}.wav',fd(c),SR,subtype='PCM_16'); np.save(f'/tmp/x/r16_{t}_{m}_{n}.npy',c.astype(np.float32))
    if n=='final': sf.write(f'{R}audio/{NAME[t]}__reference_original.wav',fd(ref[SR:26*SR]*G0),SR,subtype='PCM_16')
if __name__=='__main__':
    os.makedirs(R+'audio',exist_ok=True); os.makedirs(R+'work',exist_ok=True); lt=list('ABCD')
    if not os.path.exists('/tmp/w/key16.txt'): secrets.SystemRandom().shuffle(lt); open('/tmp/w/key16.txt','w').write(str(dict(zip(NM,lt))))
    K=ast.literal_eval(open('/tmp/w/key16.txt').read())
    with cf.ProcessPoolExecutor(4) as e: list(e.map(one,[(t,m,n,K) for t,m in J for n in ('stock','split','final','steady') if not (n=='steady' and t in('equazion','energize'))]))
