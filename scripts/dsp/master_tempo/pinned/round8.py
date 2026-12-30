"""Round 8: pinned against slim, stock, Rubber Band and Bungee, lettered at random. 20 s per clip."""
from ev import *; from lock import lock; import soundfile as sf, secrets, concurrent.futures as cf, sys, ast
from scipy.signal import resample_poly
PIN=dict(how=('pv','fill'),fc=(350,),N=(4096,512),g=(10.,2.5),F=(8.,1.5),ov=8,sl=5.)
SRC=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust',rainbow='Rainbow in the Sky'); G0=10**(-6/20); NM=['pinned','slim','stock','Rubber Band','Bungee']
MD={'tempo-16%':(.84,1,1),'tempo+16%':(1.16,1,1),'tempo-40%':(.6,1,1),'tempo+50%':(1.5,1,1),'key_up2':(49/55,49,55),'key_down2':(55/49,55,49)}
R='/tmp/review10/'
def fd(c): n=len(c); return np.clip(c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None],-1,1)
def st(t,r):
    f=f'/tmp/x/s8_{t}_{r:.4f}.raw'
    if not os.path.exists(f): subprocess.run(['./run.sh','seg',str(round((r-1)*100,6)),f'in_{t}.raw',f,'28'],cwd='/tmp/w',capture_output=True)
    return load(f)[:,::-1]
def job(a):
    t,m=a; K=ast.literal_eval(open('/tmp/w/key10.txt').read()); r,u,d=MD[m]; x=load(f'/tmp/w/in_{t}.raw')[:int(SR*min(46,26*max(r,1)))]; lg=[]
    for n,f in zip(NM,(lambda:lock(x,r,**PIN),lambda:slim(x,r),lambda:st(t,r),lambda:rb(x,r),lambda:bun(x,r))):
        y=f()
        # line up: delay found on the treble envelope over the whole clip
        X,Y=env(x,(200,8000)),env(y,(200,8000)); k=np.arange(4000,30000,1); W=X[np.clip((k*r).astype(int),0,len(X)-1)]; W=W-W.mean(); best=max(range(-400,401,2),key=lambda q:np.dot(W,Y[np.clip(k+q,0,len(Y)-1)]-Y[k].mean())/np.linalg.norm(Y[np.clip(k+q,0,len(Y)-1)]-Y[k].mean())); lag=best*22
        y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]
        if u!=d: y=resample_poly(y,u,d,axis=0)
        a0=int(SR/(r if u==d else 1)); c=y[a0:a0+20*SR]*G0; assert len(c)==20*SR,(t,m,n,len(c)); np.save(f'/tmp/x/r8_{t}_{m}_{n}.npy',c.astype(np.float32)); sf.write(f'{R}audio/{SRC[t]}__{m}__{K[n]}.wav',fd(c),SR,subtype='PCM_16'); lg.append(f'{n} lag {lag/44.1:.0f} pk {abs(c).max():.2f}')
    if m=='tempo-16%': sf.write(f'{R}audio/{SRC[t]}__reference_original.wav',fd(load(f"/tmp/w/in_{t}.raw")[SR:32*SR]*G0),SR,subtype='PCM_16')
    return t,m,lg
if __name__=='__main__':
    os.makedirs(R+'audio',exist_ok=True); os.makedirs(R+'work',exist_ok=True)
    if not os.path.exists('/tmp/w/key10.txt'): L=list('ABCDE'); secrets.SystemRandom().shuffle(L); open('/tmp/w/key10.txt','w').write(str(dict(zip(NM,L))))
    M=[m for m in MD if m in sys.argv[1].split(',')]
    with cf.ProcessPoolExecutor(4) as e:
        for o in e.map(job,[(t,m) for m in M for t in SRC]): print(*o)
