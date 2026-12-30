"""Voice path: one phase vocoder over the whole range above the bass, steady clock, restarted only at strong hits.
Noise (breath, room, cymbals) keeps its own randomness instead of being locked into tones, and every band keeps its level."""
from ev import *; from mix import *
from scipy.ndimage import median_filter,uniform_filter1d
@njit(cache=True)
def _sync(o,m,s,D,L):
    b=-9.;bd=0
    for d in range(-D,D+1,2):
        a=0.;e=1e-9;f=1e-9
        for i in range(0,L,2):
            q=m[s+d+i]; a+=o[i]*q; e+=q*q; f+=o[i]*o[i]
        v=a/np.sqrt(e*f)-.04*abs(d)/D
        if v>b: b=v;bd=d
    return bd,b
def vpv(x,own,MX,MY,rate,n,N=2048,ov=8,g=0,F=66,V=0,fz=0.,lev=True,guard=1.,lock_=True,seed=1,sync=0.,steer=0.,adv=False,gains=None):
    wk=None
    mm=np.pad(x.sum(1),(2*N+N//ov,2*N)); D=int(sync*G)
    H=N//ov; w=np.hanning(N+1)[:-1]; Pd=2*N+H; xp=np.pad(x,((Pd,Pd+2*N),(0,0))); out=np.zeros((n+4*N,2)); k=np.arange(N//2+1); rng=np.random.default_rng(seed)
    own=[t for t in own if t>g+SR//100]; A0=[-1e9]+[t-g for t in own]; fr=lambda s:np.fft.rfft(xp[s+Pd-N//2:s+Pd+N//2]*w[:,None],axis=0)
    # how noisy each bin is, from the source: neither steady in time nor peaked at one moment
    hs=512; nf=(len(x))//hs; M=np.array([np.sqrt((abs(fr(i*hs))**2).sum(1)) for i in range(nf)]); a=median_filter(M,(9,1))**2; b=median_filter(M,(1,11 if N<4096 else 21))**2; rs=a/(a+b+1e-12); noi=np.clip(1-abs(2*rs-1),0,1); ton=np.clip((rs-.5)*2,0,1)
    edges=np.unique(np.round(np.geomspace(4,N//2+1,28)).astype(int)); bi=np.clip(np.searchsorted(edges,k,'right')-1,0,len(edges)-2); nb=len(edges)-1; P0=M**2
    for j,ta in enumerate(A0):
        tb=A0[j+1] if j+1<len(A0) else 1e12; oa=0 if j==0 else (ta+g)/rate-g; ob=min(n,(tb+g)/rate-g if tb<1e11 else n)
        if ob<=oa: continue
        oa=int(oa); ob=int(ob); L=ob-oa+F; buf=np.zeros((L+2*N,2)); nm=np.zeros(L+2*N); R=np.ones(N//2+1,complex); Ap=None; s0=None; smax=tb-guard*N/2
        for i in range(-(N//2)//H,(L+N//2)//H+1):
            c=oa+i*H; s=np.interp(c,MX,MY) if j or c>0 else c*rate
            if j and c<oa+g+V: s=ta+(c-oa)
            if j==0: s=max(0,s)
            s=int(round(min(s,max(smax,(ta+(V+g if V+g<N/2 else N/2)) if j else 0))))
            if s+Pd+N//2>len(xp) or s+Pd-N//2-H<0: break
            q=i*H-N//2+N; ok=False
            if D and Ap is not None and s-s0!=H and q>=0 and s+Pd-N//2-D>H and s+Pd+N//2+D<len(xp):
                o0=q+N//8; Lq=N-H-N//4; o_=(buf[o0:o0+Lq]/np.maximum(nm[o0:o0+Lq],.3)[:,None]).sum(1); d,v=_sync(o_,mm,s+Pd-N//2+N//8,D,Lq); s2=s+d
                if tb>1e11 or s2<=smax: s=s2
            A=fr(s); free=Ap is not None and s-s0!=H
            if free:
                B=None if adv else fr(s-H); P=(abs(A)**2).sum(1); pk=np.flatnonzero((P[2:-2]>P[1:-3])&(P[2:-2]>=P[3:-1])&(P[2:-2]>P[:-4])&(P[2:-2]>=P[4:]))+2
                own_=pk[np.searchsorted((pk[:-1]+pk[1:])/2,k)] if len(pk) and lock_ else k
                if adv:                                       # frequency from how far the phase moved since the last frame: saves a whole transform
                    hs_=s-s0; w0=2*np.pi*k/N; dA=u((A*Ap.conj()).sum(1))
                    if hs_>0: wk=w0+(lambda v:np.angle(np.exp(1j*v)))(np.angle(dA)-w0*hs_)/hs_
                    if wk is None: wk=w0
                    R=u(R*np.exp(1j*wk*H)*dA.conj())[own_]
                else: R=u(R*u((A*B.conj()).sum(1))*u((A*Ap.conj()).sum(1)).conj())[own_]
                if steer: ps_=np.angle(R); lim=steer*H/SR; R=R*np.exp(-1j*np.clip(ps_,-lim,lim))
                if fz: q=min(max(s//hs,0),nf-1); R=R*np.exp(1j*np.pi*fz*noi[q]*(rng.random(len(k))-.5)*2)
            Ap=A; s0=s; y=np.fft.irfft(A*R[:,None],axis=0)*w[:,None]; q=i*H-N//2+N
            if q<0 or q+N>len(buf): continue
            buf[q:q+N]+=y; nm[q:q+N]+=w*w
        z=(buf/np.maximum(nm,.3)[:,None])[N:N+L]; f=np.sin(np.pi/2*(np.arange(F)+.5)/F)**2
        if j: z[:F]*=f[:,None]
        if tb<1e11: z[-F:]*=f[::-1,None]
        e=min(oa+L,n+N); out[oa:e]+=z[:e-oa]
    out=out[:n]
    if lev:                                                   # each of 27 bands back to the level the source has at that moment
        Hh=512; m=(n+N)//Hh; op=np.pad(out,((N,2*N),(0,0))); y=np.zeros_like(op); nm=np.zeros(len(op)); X=[]; E=[]
        for i in range(m): X.append(np.fft.rfft(op[i*Hh:i*Hh+N]*w[:,None],axis=0))
        E=np.array([np.bincount(bi,(abs(A)**2).sum(1),nb) for A in X]); s=np.interp(np.arange(m)*Hh+N/2-N,MX,MY)/hs; Q=np.array([np.bincount(bi,p,nb) for p in P0]); T_=np.array([np.interp(s,np.arange(nf),Q[:,b]) for b in range(nb)]).T
        sm=lambda v:uniform_filter1d(v,9,axis=0); G_=np.clip(np.sqrt((sm(T_)+1e-6)/(sm(E)+1e-6)),.7,1.6); ce=np.sqrt(edges[:-1]*edges[1:])
        for i in range(m): y[i*Hh:i*Hh+N]+=np.fft.irfft(X[i]*np.interp(k,ce,G_[i])[:,None],axis=0)*w[:,None]; nm[i*Hh:i*Hh+N]+=w*w
        out=(y/np.maximum(nm,.1)[:,None])[N:N+n]
    return out
def noisecorr(x,y,r,f0,f1,N=1024):
    """do quiet, noisy bins ring? likeness of their level one window apart, output minus source (0 = natural)"""
    a=[]
    for z in(x,y):
        m=z.mean(1); at=np.arange(N,len(m)-2*N,300); w=np.hanning(N); S=lambda o:np.log(abs(np.array([np.fft.rfft(m[t+o:t+o+N]*w) for t in at]))+1e-7)[:,int(f0/SR*N):int(f1/SR*N)]
        d=lambda v:v-median_filter(v,(1,15)); A,B=d(S(0)),d(S(N)); a.append((A*B).mean()/np.sqrt((A*A).mean()*(B*B).mean()))
    return a[1]-a[0]

def bandlev(out,x,MX,MY,fixed=None,N=2048,Hh=1024,f0=200,f1=7000):
    """level of the finished sum per band, against the source; fixed = one gain per band for the whole piece"""
    w=np.hanning(N+1)[:-1]; k=np.arange(N//2+1); ed=np.unique(np.round(np.geomspace(4,N//2+1,28)).astype(int)); bi=np.clip(np.searchsorted(ed,k,'right')-1,0,len(ed)-2); nb=len(ed)-1; ce=np.sqrt(ed[:-1]*ed[1:])
    op=np.pad(out,((N,2*N),(0,0))); xp=np.pad(x,((N,2*N),(0,0))); m=(len(out)+N)//Hh; X=[np.fft.rfft(op[i*Hh:i*Hh+N]*w[:,None],axis=0) for i in range(m)]; s=np.clip(np.interp(np.arange(m)*Hh+N/2-N,MX,MY)+N/2,0,len(x)+N).astype(int)
    pw=lambda A:np.bincount(bi,(abs(A)**2).sum(1),nb); E=np.array([pw(A) for A in X]); T=np.array([pw(np.fft.rfft(xp[q:q+N]*w[:,None],axis=0)) for q in s])
    sm=(lambda v:np.repeat(v.sum(0)[None],m,0)) if fixed is not None else (lambda v:uniform_filter1d(v,9,axis=0)); G_=np.clip(np.sqrt((sm(T)+1e-6)/(sm(E)+1e-6)),.7,1.6)
    if fixed is not None and len(fixed): G_=np.repeat(np.array(fixed)[None],m,0)
    f=k*SR/N; on=np.clip((f-f0)/40,0,1)*np.clip((f1-f)/200,0,1); y=np.zeros_like(op); nm=np.zeros(len(op))
    for i in range(m): g=1+on*(np.interp(k,ce,G_[i])-1); y[i*Hh:i*Hh+N]+=np.fft.irfft(X[i]*g[:,None],axis=0); nm[i*Hh:i*Hh+N]+=w
    return (y/np.maximum(nm,.1)[:,None])[N:N+len(out)],G_.mean(0)
def pulse(x,y,f0,f1,m0=70,m1=350):
    """strength of the voice's own pulses in a band, output minus source, dB (below 0 = blurred, phasey)"""
    from scipy.signal import hilbert
    o=[]
    for z in(x,y):
        b=sosfilt(butter(4,(f0,f1),'band',fs=SR,output='sos'),z.sum(1)); e=abs(hilbert(b)); l=sosfilt(butter(2,30,'low',fs=SR,output='sos'),e); q=sosfilt(butter(4,(m0,m1),'band',fs=SR,output='sos'),e); o.append(10*np.log10((q**2).mean()/(l**2).mean()))
    return o[1]-o[0]
