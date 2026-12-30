"""Round 12: pinned, third version (mix) against round 10 (split), slim, stock."""
from ev import *; import os,subprocess
from mix import mix; from round8 import *; import round8
BASE=dict(PIN,steer=20.,lev=25.,slo=3.,th=(5,5,4),rel=(.08,.07,.04)); CF=dict(split=BASE,smooth=dict(BASE,how=('pv','pv','fill'),fc=(350,7000),N=(4096,2048,512),g=(10.,2.5,2.5),F=(8.,1.5,1.5),steer=0.,slo=0.,msteer=0.,allhi=True,steep=6.,jit=.5,th=(5,8,4),rel=(.08,.15,.04))); MD['tempo-42%']=(.58,1,1); R='/tmp/review14/'; KF='/tmp/w/key14.txt'; NM=['mix','split','slim','stock']
def one(a):
    t,m,n,K=a; r,u,d=MD[m]; V=t=='vocals'; name=SRC.get(t,'Rainbow vocals'); f8=f'/tmp/x/r8_{t}_{m}_{n}.npy'
    x=load(f"/tmp/w/in_{'rainbow' if V else t}.raw"); x=x[13*SR:] if V else x; x=x[:int(SR*min(46,26*max(r,1)))]
    if n!='mix' and V: c=np.load(f'/tmp/x/r11_{t}_{m}_{n}.npy'); x=x
    elif n!='mix': c=np.load(f'/tmp/x/r10_{t}_{m}_{n}.npy' if n=='split' else f8)
    else:
        if n=='stock':
            f=f'/tmp/x/sv_{r}.raw'; x.astype('<f8')
            if not os.path.exists(f):
                (np.clip(x[:,::-1],-1,1)*32767).astype('<i2').tofile('/tmp/w/in_voc9.raw'); subprocess.run(['./run.sh','seg',str(round((r-1)*100,6)),f,'in_voc9.raw','28'][:3]+['in_voc9.raw',f,'28'],cwd='/tmp/w',capture_output=True)
            y=load(f)[:,::-1]
        else: y=slim(x,r) if n=='slim' else mix(x,r,thr=(.5,.6)) if n=='mix' else lock(x,r,**CF[n])
        X,Y=env(x,(200,8000)),env(y,(200,8000)); k=np.arange(4000,30000); W=X[np.clip((k*r).astype(int),0,len(X)-1)]; W=W-W.mean(); z=lambda q:Y[np.clip(k+q,0,len(Y)-1)]; best=max(range(-400,401,2),key=lambda q:np.dot(W,z(q))/np.linalg.norm(z(q)-z(q).mean())); lag=best*22
        y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]
        if u!=d: y=resample_poly(y,u,d,axis=0)
        a0=int(SR/(r if u==d else 1)); c=y[a0:a0+20*SR]*G0; assert len(c)==20*SR,(a,len(c)); np.save(f'/tmp/x/r12_{t}_{m}_{n}.npy',c.astype(np.float32))
        print(t,m,n,'lag',round(lag/44.1),'corr ok',flush=True)
    sf.write(f'{R}audio/{name}__{m}__{K[n]}.wav',fd(c),SR,subtype='PCM_16')
    if n=='mix' and (m=='tempo-42%' if V else m=='tempo-16%'): sf.write(f'{R}audio/{name}__reference_original.wav',fd(x[SR:32*SR]*G0),SR,subtype='PCM_16')
if __name__=='__main__':
    os.makedirs(R+'audio',exist_ok=True); os.makedirs(R+'work',exist_ok=True)
    if not os.path.exists(KF): L=list('ABCD'); secrets.SystemRandom().shuffle(L); open(KF,'w').write(str(dict(zip(NM,L))))
    K=ast.literal_eval(open(KF).read()); J=[('vocals','tempo-42%',n,K) for n in NM]+[(t,m,n,K) for m in MD if m!='tempo-42%' for t in SRC for n in NM]
    with cf.ProcessPoolExecutor(4) as e: list(e.map(one,J))
