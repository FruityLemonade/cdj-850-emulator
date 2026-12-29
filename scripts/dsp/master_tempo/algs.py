import numpy as np
from numba import njit
from ts import *
@njit(cache=True,fastmath=True)
def _ws(x,lo,hi,on,rate,n,D,fmax,fmin,cl,dec,drums,wp,wn):
    out=np.zeros((n,2)); N=len(x); p=0;o=0; J=[(0,0,0.,0.)]; oi=0; last=-10000
    G=SR/1000
    while o<n:
        d=o*rate-p; ad=abs(d)
        while oi<len(on) and on[oi]<p-int(60*G): oi+=1
        # next attack ahead of p
        nxt=1<<40
        for k in range(oi,len(on)):
            if on[k]>p: nxt=on[k]; break
        dist=nxt-p
        pre=drums and dist<int(34*G) and ad>3*G            # settle the drift just before an attack
        if o-last>int(4*G) and (ad>6*G or pre) and p>int(60*G) and p+int(90*G)<N:
            best=-9.; bL=0; bc=0.; s=1 if d>0 else -1
            W=(wp if pre else wn)*G
            Lmin=max(int(3*G),int(ad-W)); Lmax=int(ad+W)
            a0=0.;a1=0.
            for i in range(0,cl,dec): a0+=lo[p+i]**2; a1+=hi[p+i]**2
            f0=int(fmin)
            for ph in range(2):
                r=range(Lmin,Lmax,dec) if ph==0 else range(max(Lmin,abs(bL)-dec),abs(bL)+dec+1)
                if ph==1 and best<-8: break
                for L in r:
                    q=p+s*L; A=min(p,q); B=max(p,q)
                    ok=True
                    if drums:
                        for k in range(oi,len(on)):
                            if on[k]>B+f0: break
                            if on[k]+int(8*G)>A: ok=False; break
                    if not ok: continue
                    c0=0.;b0=0.;c1=0.;b1=0.
                    for i in range(0,cl,dec):
                        c0+=lo[p+i]*lo[q+i]; b0+=lo[q+i]**2; c1+=hi[p+i]*hi[q+i]; b1+=hi[q+i]**2
                    e0=a0+b0; e1=a1+b1
                    # similarity 2ab/(a2+b2): also punishes level jumps; weight the bands half by energy, half equal
                    r0=2*c0/(e0+1e-9); r1=2*c1/(e1+1e-9)
                    w0=.5*e0/(e0+e1+1e-9)+.25*(e0>1e-4*cl/dec); w1=.5*e1/(e0+e1+1e-9)+.25*(e1>1e-4*cl/dec)
                    c=(r0*w0+r1*w1)/(w0+w1+1e-9) if e0+e1>1e-5*cl/dec else 1.
                    sc=c-.25*(abs(d-s*L)/(D*G))
                    if sc>best or ph==1 and sc>=best: best=sc;bL=s*L;bc=c
            th=.97-.55*max(0.,min(1.,(ad/G-6)/(D-6)))
            force=ad>1.5*D*G
            if best>-8 and (bc>th or pre or force):
                q=p+bL; F=int(fmin+(fmax-fmin)*max(0.,min(1.,(bc-.5)/.45)))
                B=max(p,q)
                if drums:
                    for k in range(oi,len(on)):
                        if on[k]>B: F=min(F,max(int(fmin),on[k]-B)); break
                F=min(F,n-o); c=max(0.,min(1.,bc))
                for i in range(F):
                    w=.5-.5*np.cos(np.pi*(i+.5)/F); g=1/np.sqrt(w*w+(1-w)**2+2*w*(1-w)*c)
                    for h in range(2): out[o+i,h]=g*((1-w)*x[p+i,h]+w*x[q+i,h])
                J.append((o,bL,bc,d)); o+=F; p=q+F; last=o; continue
            if best<=-8 and force and ad>2*D*G:                # nothing legal: plain jump
                p+=int(d); J.append((o,int(d),-1.,d)); last=o
        for i in range(min(64,n-o)):
            if p+i<N:
                out[o+i,0]=x[p+i,0]; out[o+i,1]=x[p+i,1]
        o+=64;p+=64
    return out,J[1:]
def wsola2(x,rate,on=None,D=20,fmax=18,fmin=5,cl=14,drums=True,wp=4,wn=12,flo=250):
    m=x.sum(1)/2; lo=sosfilt(butter(2,flo,output='sos',fs=SR),m); hi=sosfilt(butter(1,[300,5000],'band',output='sos',fs=SR),m)
    if on is None: on=merge(onsets(x))
    t=np.array([max(0,a[0]-32) for a in on]+[1<<40]); G=SR/1000
    return _ws(x,lo,hi,t,rate,int(len(x)/rate)-SR//2,float(D),fmax*G,fmin*G,int(cl*G),4,drums,float(wp),float(wn))
def timemap(on,rate,n,N,H,pre,post,gapmin,where=None):
    """anchors: source runs 1:1 over [ta-pre, ta+post]; returns source centre for each output frame"""
    X=[0.];Y=[0.]
    used=[]
    for t,nv,b in sorted(on,key=lambda a:-(a[1]+(12 if a[2]=='low' else 0))):
        if all(abs(t-u)>pre+post+gapmin for u in used): used.append(t)
    used.sort()
    for t in used:
        to=t/rate if where is None else where(t)
        if to-pre>X[-1]+gapmin/2: X+= [to-pre,to+post]; Y+=[t-pre,t+post]
    X.append(X[-1]+1e7);Y.append(X[-1]*rate)
    return np.interp(np.arange(n//H)*H,X,Y),np.array([t/rate if where is None else where(t) for t in used])
def pv2(x,rate,on=None,N=4096,ov=4,lock=True,kmin=200,pre=None,post=None,where=None,split_reset=False):
    """Phase vocoder without frequency estimates: rotation *= u(A B*) conj(u(A Aprev*)) summed over both channels,
    identity phase locking; attacks are played 1:1 with the phases reset as they enter the window."""
    H=N//ov; w=np.hanning(N+1)[:-1]; n=int(len(x)/rate)-SR//2; out=np.zeros((n+2*N,2)); norm=np.zeros(n+2*N)
    if on is None: on=merge(onsets(x))
    pre=N*3//8 if pre is None else pre; post=N//4 if post is None else post
    S,anc=timemap(on if lock else [],rate,n,N,H,pre,post,N//4,where)
    lowset=set(a[0] for a in on if a[2]=='low'); used=np.array([min(on,key=lambda a:abs((a[0]/rate if where is None else where(a[0]))-c))[0] for c in anc]) if split_reset else None
    full=set((np.ceil((anc-pre)/H)).astype(int)[[u_ in lowset for u_ in used]].tolist()) if split_reset and len(anc) else set()
    starts=(np.ceil((anc-pre)/H)).astype(int); R=None; Ap=None; xp=np.pad(x,((N//2+H,2*N),(0,0))); kr=int(kmin*N/SR); starts=set(starts.tolist()); k=np.arange(N//2+1)
    u=lambda z:z/np.maximum(np.abs(z),1e-12)
    for i in range(n//H):
        t=int(round(S[i]))+H
        A=np.fft.rfft(xp[t:t+N]*w[:,None],axis=0)
        if R is None: R=np.ones(N//2+1,complex)
        else:
            B=np.fft.rfft(xp[t-H:t-H+N]*w[:,None],axis=0); P=(np.abs(A)**2).sum(1)
            pk=np.flatnonzero((P[2:-2]>P[1:-3])&(P[2:-2]>=P[3:-1])&(P[2:-2]>P[:-4])&(P[2:-2]>=P[4:]))+2
            if len(pk)==0: pk=np.array([1])
            own=pk[np.searchsorted((pk[:-1]+pk[1:])/2,k)]
            Rn=u(R*u((A*B.conj()).sum(1))*u((A*Ap.conj()).sum(1)).conj())
            R=Rn[own]
            if lock and i in starts: R=R.copy(); R[0 if i in full else kr:]=1
        y=np.fft.irfft(A*R[:,None],axis=0)*w[:,None]; Ap=A; o=i*H; out[o:o+N]+=y; norm[o:o+N]+=w**2
    return (out/np.maximum(norm,.1)[:,None])[N//2:n],anc
def split(x,fc):
    lo=sosfiltfilt(butter(3,fc,output='sos',fs=SR),x,axis=0); return lo,x-lo
def lowpv(lo,rate,on,N=4096,lock=True,ov=4,**k):
    """bass band only: same as pv2 on the band; on a DSP this runs decimated by 16 (N=256)"""
    return pv2(lo,rate,on,N=N,ov=ov,lock=lock,kmin=1e4,**k)[0]
def hybrid(x,rate,on=None,fc=180,D=14,wp=3,wn=9,cl=12,fmax=14,fmin=4,lock=True,N=4096,flo=900,**k):
    if on is None: on=merge(onsets(x))
    lo,hi=split(x,fc)
    a=lowpv(lo,rate,[q for q in on if q[2]=='low'],N=N,lock=lock,**k); b,J=wsola2(hi,rate,on,D=D,wp=wp,wn=wn,cl=cl,fmax=fmax,fmin=fmin,flo=flo); n=min(len(a),len(b)); return a[:n]+b[:n],J

def hybrid2(x,rate,on=None,fc=180,D=14,wp=3,wn=9,cl=12,fmax=14,fmin=4,N=4096,flo=900,pre=None,post=None,kmin=0,anchor='low'):
    if on is None: on=merge(onsets(x))
    lo,hi=split(x,fc); b,J=wsola2(hi,rate,on,D=D,wp=wp,wn=wn,cl=cl,fmax=fmax,fmin=fmin,flo=flo)
    jo=np.array([j[0] for j in J]); cs=np.concatenate([[0],np.cumsum([j[1] for j in J])])
    P=lambda o:o+cs[np.searchsorted(jo,o,'right')]
    def where(t):                       # output time at which the upper band plays source sample t
        c=np.arange(int(t/rate)-2500,int(t/rate)+2500); return float(c[np.argmin(abs(P(c)-t))])
    a,_=pv2(lo,rate,[q for q in on if q[2]=='low' and q[0]>SR//4],N=N,kmin=kmin,pre=pre,post=post,where=where)
    n=min(len(a),len(b)); return a[:n]+b[:n],J
