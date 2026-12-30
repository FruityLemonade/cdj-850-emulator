"""Pinned stretch: every attack is pinned to its exact place and played untouched; only what lies between attacks is stretched,
by a phase vocoder in three bands that share one time map. A band starts afresh at its own attacks, and its frames
never reach into the next one, so nothing smears ahead of a hit."""
import sys; sys.path.insert(0,'/tmp/coder'); sys.path.insert(0,'/tmp/w')
import numpy as np
from scipy.signal import butter,sosfilt,firwin,oaconvolve
from numba import njit
SR=44100; G=44.1
def detect(m,lo,hi,W,th,rel,hold=40,St=32):
    b=m
    if lo: b=sosfilt(butter(2,lo,'high',fs=SR,output='sos'),b)
    if hi: b=sosfilt(butter(2,hi,'low',fs=SR,output='sos'),b)
    n=len(b)//St; e=(b[:n*St].reshape(n,St)**2).mean(1); c=np.cumsum(np.pad(e,(1,0))); i=np.arange(n)
    post=(c[np.minimum(i+W,n)]-c[i])/W; P=32; pre=(c[i]-c[np.maximum(i-P,0)])/P; pk=np.zeros(n); g=0
    for k in range(n): g=max(post[k],g*.99925); pk[k]=g
    nov=10*np.log10((post+1e-7)/(pre+1e-7)); nov[post<pk*rel]=0; r=[]; k=1; hold=int(hold*G/St)
    while k<n-W-1:
        if nov[k]>th and nov[k]>=nov[max(0,k-6):k+10].max():
            r.append((k*St,nov[k])); k+=hold
        else: k+=1
    return r
def bands(x,fc,sp=3.3):
    o=[];r=x
    for f in fc:
        h=firwin(int(SR/f*sp)//2*2+1,f,fs=SR); l=oaconvolve(r,h[:,None],mode='same',axes=0); o.append(l); r=r-l
    return o+[r]
def tmap(T,rate,n,V):
    """T: pinned source times. Returns arrays (out,src) of the piecewise-linear map"""
    X=[0.];Y=[0.]
    for a,b in zip(T,list(T[1:])+[T[-1]+10*SR] if T else []):
        L=b-a; v=min(V,.6*L,.6*L/rate); X+=[a/rate,a/rate+v]; Y+=[a,a+v]
    if T: X.append((T[-1]+600*SR)/rate); Y.append(T[-1]+600*SR)          # keep moving after the last hit
    else: X.append(600*SR/rate); Y.append(600*SR)
    return np.array(X),np.array(Y)
u=lambda z:z/np.maximum(np.abs(z),1e-12)
def pv(x,own,MX,MY,rate,n,N,ov,g,F,V,guard=True,ref=None,steer=0.,sf=180.,slo=0.,jit=0.):
    """own: this band's attacks (source times). g: how far ahead of the attack a new piece starts, F: crossfade"""
    H=N//ov; w=np.hanning(N+1)[:-1]; Pd=2*N+H; xp=np.pad(x,((Pd,Pd+N),(0,0))); out=np.zeros((n+4*N,2)); k=np.arange(N//2+1)
    rng=np.random.default_rng(1); own=[t for t in own if t>g+SR//100]; A0=[-1e9]+[t-g for t in own]; fr=lambda s:np.fft.rfft(xp[s+Pd-N//2:s+Pd+N//2]*w[:,None],axis=0)
    for j,ta in enumerate(A0):
        tb=A0[j+1] if j+1<len(A0) else 1e12
        oa=0 if j==0 else (ta+g)/rate-g; ob=min(n,(tb+g)/rate-g if tb<1e11 else n)
        if ob<=oa: continue
        oa=int(oa); ob=int(ob); L=ob-oa+F; buf=np.zeros((L+2*N,2)); nm=np.zeros(L+2*N); R=np.ones(N//2+1,complex); Ap=None; s0=None
        smax=tb-N/2 if guard else 1e12
        for i in range(-(N//2)//H,(L+N//2)//H+1):
            c=oa+i*H; s=np.interp(c,MX,MY) if j or c>0 else c*rate
            if j and c<oa+g+V: s=ta+(c-oa)
            if j==0: s=max(0,s)
            sw=s; s=min(s,max(smax,(ta+(V+g if V+g<N/2 else N/2)) if j else 0)); s=int(round(s-(rng.random()*jit*N if s<sw-1 and jit and s-jit*N>ta+N/2 else 0))); gn=1.
            if s<sw-1 and s+Pd-N//2>=0:                      # held frame: follow the level the band really has there
                q=int(min(sw,tb-F)); h=N//8; l1=(xp[q+Pd-h:q+Pd+h]**2).mean(); l0=((xp[s+Pd-N//2:s+Pd+N//2]*w[:,None])**2).sum()/2/(w*w).sum(); gn=min(1.,np.sqrt((l1+1e-9)/(l0+1e-9)))
            if s+Pd+N//2>len(xp) or s+Pd-N//2-H<0: break
            A=fr(s)
            if Ap is not None and s-s0!=H:
                B=fr(s-H); P=(np.abs(A)**2).sum(1); pk=np.flatnonzero((P[2:-2]>P[1:-3])&(P[2:-2]>=P[3:-1])&(P[2:-2]>P[:-4])&(P[2:-2]>=P[4:]))+2
                own_=pk[np.searchsorted((pk[:-1]+pk[1:])/2,k)] if len(pk) else k
                R=u(R*u((A*B.conj()).sum(1))*u((A*Ap.conj()).sum(1)).conj())[own_]
            if ref is not None and steer and c>0:            # lean the phases towards the treble path, so both meet in step
                q=ref[0].searchsorted(c,'right')-1; hs=int(round(ref[1][q]+c-ref[0][q]))
                if q>=0 and hs+Pd-N//2>=0 and hs+Pd+N//2<=len(xp):
                    X=(fr(hs)*(A*R[:,None]).conj()).sum(1); Ps=(np.abs(A)**2).sum(1); X=np.convolve(X,np.ones(3),'same'); psi=np.angle(X); z_=np.clip((k*SR/N-sf)/60+.5,0,1); d=(steer*z_+slo*(1-z_))*H/SR; R=R*np.exp(1j*np.clip(psi,-d,d))
            Ap=A; s0=s; y=np.fft.irfft(A*R[:,None],axis=0)*w[:,None]*gn; q=i*H-N//2+N; 
            if q<0 or q+N>len(buf): continue
            buf[q:q+N]+=y; nm[q:q+N]+=w*w
        z=(buf/np.maximum(nm,.3)[:,None])[N:N+L]; f=np.sin(np.pi/2*(np.arange(F)+.5)/F)**2
        if j: z[:F]*=f[:,None]
        if tb<1e11: z[-F:]*=f[::-1,None]
        e=min(oa+L,n+N); out[oa:e]+=z[:e-oa]
    return out[:n]
@njit(cache=True)
def _best(m,c0,c1,L0,L1,W,st,Ls,pen,sub,pm,lam):
    b=-9.;bc=c0;bL=L0
    for c in range(c0,max(c0+1,c1),st):
        for L in range(L0,L1+1,Ls):
            a=0.;e=1e-9;f=1e-9
            q=c-L                                  # jump from c to c-L (L>0 repeats, L<0 skips)
            if q<0 or c<0 or max(q,c)+W>=len(m): continue
            for i in range(0,W,sub): a+=m[c+i]*m[q+i]; e+=m[c+i]**2; f+=m[q+i]**2
            v=a/np.sqrt(e*f)-.3*abs(np.log(e/f))-pen*(L-L0)+(lam*pm[L-L0] if len(pm)>0 else 0.)
            if v>b: b=v;bc=c;bL=L
    return b,bc,bL
COUNT=[0,0]; FAST=[0]
def best2(m,c0,c1,L0,L1,W,st,Ls,pen,sub,pm,lam):
    '''coarse look on a rough grid, then a fine one around the winner; about a fifteenth of the work of the full search'''
    COUNT[1]+=1; n1=max(1,(c1-c0+63)//64)*((L1-L0)//4+1)*(W//4); b,c,L=_best(m,c0,c1,L0,L1,W,64,4,pen,4,pm,lam); ca,cb=max(c0,c-40),min(max(c1,c0+1),c+41); la,lb=max(L0,L-3),min(L1,L+3); COUNT[0]+=n1+((cb-ca+7)//8)*(lb-la+1)*(W//2)
    b,c_,L_=_best(m,ca,cb,la,lb,W,8,1,pen,2,pm[la-L0:] if len(pm) else pm,lam); return b,c_,L_
def fill(x,own,rate,n,g,F,V,Lm=20.,W=6.,att=8.,slack=3.,sur=0.,pen=.008,low=False,pg=True,lam=0.,log=None):
    """treble: time domain. Between two pins the missing or spare time is made up by a few joins, each where the sound matches best"""
    m=x.sum(1); N=len(x); out=np.zeros((n+SR,2)); W=int(W*G); att=int(att*G); sl=int(slack*G)
    A=[0]+[int(t-g) for t in own if t>g+SR//100]; O=[0]+[int(round((t+g)/rate-g)) for t in A[1:]]
    up=np.sin(np.pi/2*(np.arange(F)+.5)/F)[:,None]**2; t=(np.arange(W)+.5)/W; f=.5-.5*np.cos(np.pi*t); take=lambda s,e:x[np.clip(np.arange(s,e),0,N-1)]
    for j in range(len(A)):
        last=j+1==len(A); oa=O[j]; oe=n if last else min(n,O[j+1])
        if oe<=oa: continue
        Lo=oe-oa; Ls=int(Lo*rate) if last else A[j+1]-A[j]; D=Lo-Ls; nj=int(np.ceil(abs(D)/(Lm*G))) if abs(D)>8 else 0; E=Lo+F
        if log is not None: log.append((oa,A[j]))
        z=take(A[j],A[j]+E).copy(); po,ps=0,A[j]; done=0; lo=A[j]+min(int(V),int(.4*Ls)); hi=A[j]+Ls-W-F
        for i in range(nj):
            if sur and (D-done)<=0<D: break
            k=nj-i; L=min(D-done,0)/k if D<0 else max(D-done,0)/k; fl=0 if k==1 or sur else sl; fb=int(sur*G) if sur else fl; c1=lo+(hi-lo)*(i+1)/nj-(abs(L)+fl if D<0 else 0); c0=max(lo+(hi-lo)*i/nj,ps+W)
            if D>0: c0=max(c0,A[j]+att+L+fb)
            c0=int(min(c0,hi)); c1=int(max(c0+1,min(c1,hi)))
            pm=np.zeros(0)
            if k==1 and lam and not last and sur:             # how well the end of this piece will meet the next pin
                L0_=int(round(L))-fl; s0=int(round(L0_-(D-done))); w=W; q=A[j+1]-w//2; pm=np.zeros(fb+fl+1); a=m[max(q,0):q+w]; st_=4 if low else 2
                for e_ in range(0,fb+fl+1,st_):
                    b=m[max(0,q-s0-e_):max(0,q-s0-e_+w)]
                    if len(b)==len(a): pm[e_]=2*(a@b)/(a@a+b@b+1e-9)-1
                pm=np.interp(np.arange(len(pm)),np.arange(0,len(pm),st_),pm[::st_])
            s_,c,L=(best2 if FAST[0] else _best)(m,c0,c1,int(round(L))-fl,int(round(L))+fb,W,*(((64,8,pen/G,8) if low==1 else (32,4,pen/G,4)) if low else (16,2,pen/G,2)),pm,lam); o=po+c-ps; ns=c-L; done+=L
            if o>=E or c<ps: break
            q=take(ns,ns+E-o); w=min(W,E-o); a=z[o:o+w].sum(1); b=q[:w].sum(1); r=np.clip(2*(a@b)/(a@a+b@b+1e-12),-.3,1); gn=1/np.sqrt(f*f+(1-f)**2+2*f*(1-f)*r)
            z[o:o+w]=z[o:o+w]*((1-f)*gn)[:w,None]+q[:w]*(f*gn)[:w,None]; z[o+w:]=q[w:]; po,ps=o,ns
            if log is not None: log.append((oa+o+w//2,ns+w//2))
        if j and pg:                                     # level held across the pin as well
            a=tail.sum(1); b=z[:F].sum(1); r=np.clip(2*(a@b)/(a@a+b@b+1e-12),-.6,1); v=up[:,0]; g1=1/np.sqrt(v*v+(1-v)**2+2*v*(1-v)*r); q=min(a@a,b@b)/(max(a@a,b@b)+1e-12); g1=1+(g1-1)*min(1,4*q); z[:F]=z[:F]*(v*g1)[:,None]+tail*((1-v)*g1)[:,None]
        elif j: z[:F]=z[:F]*up+tail*up[::-1]
        tail=z[E-F:].copy()
        if not last: z=z[:E-F]
        out[oa:oa+len(z)]+=z
    return out[:n]
DEF=dict(f0=(),jit=0.,msteer=None,slo=0.,lev=0.,steer=0.,sf=180.,steep=3.3,lam=0.,lowmid=False,how=('low','fill','fill'),allhi=False,lLm=28.,lW=14.,latt=10.,lsur=22.,lpen=.004,sur=0.,pen=.008,Lm=20.,W=6.,sl=3.,fc=(250,),N=(2048,512,512),ov=4,g=(10.,2.5,1.5),F=(8.,1.5,1.),V=25.,th=(6,6,5),rel=(.1,.1,.08))
def pins(x,k):
    m=x.sum(1)/2; fc=k['fc'] or (350,); D=[detect(m,None,min(160,fc[0]),12,k['th'][0],k['rel'][0])]
    D.append(detect(m,250,2500,8,k['th'][1],k['rel'][1]))
    D.append(detect(m,max(fc[-1],2500),None,6,k['th'][2],k['rel'][2])); D=[[t for t,_ in d] for d in D]
    # one pin per event: attacks of several bands within 20 ms share the earliest time
    A=sorted((t,b) for b,d in enumerate(D) for t in d); P=[]
    for t,b in A:
        if P and t-P[-1][0]<20*G: P[-1][1].add(b)
        else: P.append((t,{b}))
    return P
def lock(x,rate,full=False,**kw):
    k={**DEF,**kw}; x=np.asarray(x,float); P=pins(x,k); T=[p[0]-16 for p in P]; n=int(len(x)/rate)-SR//2; MX,MY=tmap(T,rate,n,k['V']*G); y=0; B=bands(x,k['fc'],k['steep']); nb=len(B)
    log=[]
    for b in range(nb)[::-1]:
        own=[t for t,p in zip(T,P) if (b==0 and (0 in p[1] or t in k['f0'] or (k['lowmid'] and 1 in p[1]))) or (b==nb-1 and (2 in p[1] or nb==2 or k['allhi'])) or (0<b<nb-1 and 1 in p[1])]; how=k['how'][b]
        if how=='pv': y=y+pv(B[b],own,MX,MY,rate,n,k['N'][b],k['ov'],k['g'][b]*G,int(k['F'][b]*G),k['V']*G,jit=k['jit'] if b else 0.,ref=(np.array([q[0] for q in sorted(log)]),np.array([q[1] for q in sorted(log)])) if log else None,steer=k['steer'] if b==0 or k['msteer'] is None else k['msteer'],sf=k['sf'],slo=k['slo'] if b==0 or k['msteer'] is None else k['msteer'])
        elif how=='low': y=y+fill(B[b],own,rate,n,k['g'][b]*G,int(k['F'][b]*G),k['V']*G,Lm=k['lLm'],W=k['lW'],att=k['latt'],sur=k['lsur'],pen=k['lpen'],lam=k['lam'],low=2 if k['fc'][0]>400 else 1)
        else: y=y+fill(B[b],own,rate,n,k['g'][b]*G,int(k['F'][b]*G),k['V']*G,Lm=k['Lm'],W=k['W'],slack=k['sl'],sur=k['sur'],pen=k['pen'],lam=k['lam'],log=log)
    if k['lev']:                                         # hold the level where the two paths meet
        f=k['fc'][0]; h=firwin(1025,[f*.6,f*1.55],pass_zero=False,fs=SR); X=oaconvolve(x,h[:,None],mode='same',axes=0); Y=oaconvolve(y,h[:,None],mode='same',axes=0); Wn=int(k['lev']*G)
        ma=lambda e:np.convolve((e**2).sum(1),np.ones(Wn)/Wn,'same'); a=ma(X); b=ma(Y); q=np.clip(np.interp(np.arange(len(y)),MX,MY).astype(int),0,len(x)-1); g=np.clip(np.sqrt((a[q]+1e-8)/(b+1e-8)),.8,1.8); g=np.convolve(g,np.ones(400)/400,'same'); y=y+(g-1)[:,None]*Y
    return (y,P) if full else y
