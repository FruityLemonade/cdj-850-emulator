import numpy as np
from numba import njit
from ts import *
H=64
@njit(cache=True,fastmath=True)
def _maps(b,st,nl,dec):
    """per 64-sample hop: energy of b, and of b[i]-b[i+L] for each lag L=st*j"""
    nh=len(b)//H; D=np.zeros((nl,nh),np.float32); E=np.zeros(nh)
    for h in range(nh):
        s=0.
        for i in range(h*H,h*H+H,dec): s+=b[i]*b[i]
        E[h]=s
        for j in range(nl):
            L=j*st
            if h*H+H+L>len(b): break
            s=0.
            for i in range(h*H,h*H+H,dec): s+=(b[i]-b[i+L])**2
            D[j,h]=s
    return D,E
@njit(cache=True,fastmath=True)
def _run(x,lo,hi,m,D0,D1,D2,E0,E1,E2,P0,P1,P2,on,rate,n,st,K,Lmn,W0,W1,wt,cj,cL,al,be,ga,atk,fl,fh0,fh1,slip,gs,srate,gap,aft,jl):
    N=len(x); nl=D0.shape[0]; nh=D0.shape[1]; G=44.1; out=np.zeros((n,2)); J=[(0,0,0.,0.,0.)]
    p=0;o=0;oi=0;last=-10000; e=0.; ds=0.   # ds: current extra offset of the bass band, samples
    Fl=Fh=0; fi=0; pL=0; dsold=0.; cl=ch=1.; lead=int(8*G)
    M=np.zeros(2*nl); nsl=int(slip*G/st)
    while o<n:
        while oi<len(on) and on[oi]<p-int(60*G): oi+=1
        d=(o*rate-p)
        if fi>=max(Fl,Fh) and o-last>gap and p>int(60*G) and p+int(100*G)<N:
            # cost of not splicing within the horizon
            T=K*H
            def_=0.
            bst=1e30; bk=-1; bL=0; bsl=0
            dms=d/G; g=(rate-1)*H/G         # drift gain per hop, ms
            # cumulative drift cost without splice, and attacks ahead
            for k in range(0,K+1): def_+=al*(dms+k*g)**2
            for q in range(oi,len(on)):
                if on[q]>p+T+int(25*G): break
                if on[q]>p: def_+=be*(dms+(on[q]-p)/H*g)**2
            tail=al*12*(dms+K*g)**2
            bst=def_+tail; none=bst; pre=0.
            for k in range(0,K+1):
                pp=p+k*H; h=pp//H; dk=dms+k*g
                for j2 in range(2*nl):
                    j=j2-nl if j2>=nl else j2; sg=1 if j2<nl else -1; L=j*st
                    if L<Lmn: continue
                    if abs(dk-sg*L/G)>20 and abs(dk-sg*L/G)>abs(dk): continue
                    da=dk-sg*L/G; 
                    # cheap bound first
                    c=pre+cj+cL*L/G+al*(K-k)*(da+.5*(K-k)*g)**2+12*al*(da+(K-k)*g)**2
                    if c>=bst: continue
                    q=pp+sg*L; A=min(pp,q); B=max(pp,q); 
                    for r in range(oi,len(on)):
                        t=on[r]
                        if t>B+int(4*G):
                            if t>p+T+int(25*G): break
                            c+=be*(dms+(t-p)/H*g-sg*L/G)**2
                        elif t<=A-aft: 
                            if t>p: c+=be*(dms+(t-p)/H*g)**2
                        else: c+=atk
                    if c>=bst: continue
                    a=h if sg>0 else q//H; b_=a+int(L/H+.5)
                    s=0.;u=0.
                    for i in range(W1): s+=D1[j,a+i]; u+=E1[a+i]+E1[b_+i]
                    c+=wt[1]*s/(u+fl*W1*P1[a]+1e-9)
                    if c>=bst: continue
                    s=0.;u=0.
                    for i in range(W1): s+=D2[j,a+i]; u+=E2[a+i]+E2[b_+i]
                    c+=wt[2]*s/(u+fl*W1*P2[a]+1e-9)
                    if c>=bst: continue
                    u=0.
                    for i in range(W0): u+=E0[a+i]+E0[b_+i]
                    u+=fl*W0*P0[a]+1e-9; best=1e30; bs=0
                    for z in range(-nsl,nsl+1):       # let the bass use its own nearby lag; the offset is bled away afterwards
                        jj=j+z
                        if jj<0 or jj>=nl: continue
                        dn=ds+sg*z*st
                        if nsl>0 and abs(dn)>slip*G: continue
                        s=0.
                        for i in range(W0): s+=D0[jj,a+i]
                        v=wt[0]*s/u+gs*(dn/G)**2
                        if v<best: best=v;bs=sg*z*st
                    c+=best
                    if c<bst: bst=c;bk=k;bL=sg*L;bsl=bs
                # running cost before a splice at k+1
                pre+=al*dk*dk
            if bk==0:
                # sample-accurate refinement on the mid band
                b0=-9.;L0=bL; w=W1*H
                for L in range(bL-st,bL+st+1):
                    q=p+L; c=0.;u=1e-9
                    for i in range(0,w,2): c+=m[p+i]*m[q+i]; u+=m[q+i]**2
                    c/=np.sqrt(u)
                    if c>b0: b0=c;L0=L
                bL=L0; q=p+bL
                fmax=1<<30; B=max(p,q)
                for r in range(oi,len(on)):
                    if on[r]>B: fmax=on[r]-B; break
                w=int(10*G); c1=0.;u1=1e-9;v1=1e-9
                for i in range(0,w,2):
                    a0=hi[p+i,0]+hi[p+i,1];b1=hi[q+i,0]+hi[q+i,1]; c1+=a0*b1;u1+=a0*a0;v1+=b1*b1
                ch=max(0.,min(1.,2*c1/(u1+v1)))
                c1=0.;u1=1e-9;v1=1e-9
                for i in range(0,w+w//2,8):
                    a0=lo[p+i,0]+lo[p+i,1];b1=lo[q+bsl+i,0]+lo[q+bsl+i,1]; c1+=a0*b1;u1+=a0*a0;v1+=b1*b1
                cl=max(-.6,min(1.,2*c1/(u1+v1)))
                Fh=min(int((fh0+(fh1-fh0)*max(0.,min(1.,(ch-.5)/.45)))*G),max(int(4*G),fmax))
                Fl=min(int(jl*G),max(int(4*G),fmax+int(2*G)))
                fi=0; pL=bL; dsold=ds; ds=ds+bsl; p=q; last=o; J.append((o,bL,ch,cl,d))
        for i in range(min(H,n-o)):
            if p+i>=N-4 or p<0: continue
            if ds>0: ds=max(0.,ds-srate)
            elif ds<0: ds=min(0.,ds+srate)
            f=p+i+ds; a=int(np.floor(f)); f-=a
            wl=wh=1.
            if fi<Fl: wl=.5-.5*np.cos(np.pi*(fi+.5)/Fl)
            if fi<Fh: wh=.5-.5*np.cos(np.pi*(fi+.5)/Fh)
            gl=1/np.sqrt(wl*wl+(1-wl)**2+2*wl*(1-wl)*cl); gh=1/np.sqrt(wh*wh+(1-wh)**2+2*wh*(1-wh)*ch)
            for h in range(2):
                y0=lo[a,h]+f*(lo[a+1,h]-lo[a,h]); y1=hi[p+i,h]
                if wl<1: 
                    a2=int(p+i-pL+dsold); y0=gl*(wl*y0+(1-wl)*lo[a2,h])
                if wh<1: y1=gh*(wh*y1+(1-wh)*hi[p+i-pL,h])
                out[o+i,h]=y0+y1
            fi+=1
        o+=H;p+=H
    return out,J[1:]
def boxsplit(x,T=80):
    """linear-phase low band from three moving averages; high band = rest (exactly complementary)"""
    y=x
    for _ in range(3):
        c=np.cumsum(np.pad(y,((T//2+1,T//2),(0,0))),axis=0); y=(c[T:]-c[:-T])/T; y=y[:len(x)]
    y=np.roll(y,-1,axis=0) if T%2==0 and 0 else y
    return y,x-y
def peakhold(E,W):
    P=np.zeros_like(E); g=0.
    for i in range(len(E)): g=max(E[i],g*.997); P[i]=g
    return P
DEF=dict(K=36,Lmin=2.,Lmax=24.,W0=10,W1=6,wt=(1.6,1.2,.8),cj=.15,cL=.0,al=.0006,be=.004,ga=0.,atk=4.,fl=.1,fh0=4.,fh1=12.,slip=0.,gs=.05,srate=.02,gap=8.,aft=8.,jl=14.,T=80,f0=180)
_C={}
def stretch(x,rate,full=False,on=None,**kw):
    k=dict(DEF); k.update(kw); m=x.sum(1)/2; st=8; nl=int(k['Lmax']*44.1/st)+1+int(3*44.1/st)
    f=lambda t,b:sosfilt(butter(2,b,t,output='sos',fs=SR),m)
    key=(len(x),float(x[SR:SR+5000].sum()),nl,k['f0'])
    if key not in _C:
        b0=f('low',k['f0']); b1=f('band',[k['f0'],900]); b2=f('band',[900,5000]); _C.clear(); _C[key]=[_maps(b0,st,nl,16),_maps(b1,st,nl,8),_maps(b2,st,nl,4)],b1+.7*b2,(merge(onsets(x)) if on is None else on)
    Q,mm,o=_C[key]; t=np.array([max(0,a[0]-32) for a in o]+[1<<40]); lo,hi=boxsplit(x,k['T']); G=44.1
    y,J=_run(x,lo,hi,mm,Q[0][0],Q[1][0],Q[2][0],*[q[1] for q in Q],*[peakhold(q[1],0) for q in Q],t,rate,int(len(x)/rate)-SR//2,st,int(k['K']),int(k['Lmin']*G),int(k['W0']),int(k['W1']),np.array(k['wt']),k['cj'],k['cL'],k['al'],k['be'],k['ga'],k['atk'],k['fl'],k['fh0'],k['fh1'],k['slip'],k['gs'],k['srate'],int(k['gap']*G),int(k['aft']*G),k['jl'])
    return (y,J) if full else y
VAR={'E':lambda x,r:stretch(x,r),'F':lambda x,r:stretch(x,r,slip=2.)}
P={'R1':dict(al=.0002,cj=.3,be=.015,Lmax=29.,wt=(3.,1.5,.8),W0=14,jl=20.,K=30),'R2':dict(al=.0002,cj=.3,be=.015,Lmax=29.,wt=(4.,1.5,.8),W0=14,jl=20.,K=30,cL=.01),'Q1':dict(al=.0002,cj=.3,be=.015,Lmax=29.,wt=(3.,1.5,.8),W0=14,jl=20.),'Q2':dict(al=.0002,cj=.3,be=.03,Lmax=29.,wt=(3.,1.5,.8),W0=14,jl=20.),'Q3':dict(al=.0002,cj=.3,be=.015,Lmax=29.,wt=(3.,1.5,.8),W0=14,jl=20.,aft=5.),'G1':dict(al=.0002,cj=.3,be=.006,Lmax=29.),'G2':dict(al=.0002,cj=.3,be=.006,Lmax=29.,wt=(2.4,1.2,.8),W0=14),'G3':dict(al=.0002,cj=.3,be=.006,Lmax=29.,wt=(3.,1.5,.8),W0=14,jl=20.),'G4':dict(al=.00015,cj=.3,be=.008,Lmax=29.,wt=(2.4,1.2,.5),W0=14,jl=20.),'E1':dict(al=.0002,cj=.3),'E2':dict(al=.0002,cj=.3,be=.008),'E3':dict(al=.0001,cj=.4,be=.003),'E4':dict(al=.0002,cj=.3,W0=14,jl=20.),'F1':dict(al=.0002,cj=.3,slip=2.),'F3':dict(al=.0002,cj=.3,slip=4.,gs=.03,srate=.03)}
for k_,v_ in P.items(): VAR[k_]=lambda x,r,v_=v_:stretch(x,r,**v_)
def warm(): stretch(np.random.default_rng(0).standard_normal((SR*3,2))*.1,1.06)
if __name__=='__main__':
    import time; warm()
    for n in('equazion','stardust'):
        x=load(f'in_{n}.raw')
        for r in(1.06,.92,49/55,55/49):
            for s in(0,2.):
                t=time.time(); y,J=stretch(x,r,True,slip=s); J=np.array(J); Q=J[:,1]/44.1
                print(n,round(r,3),s,'n/s %.2f'%(len(J)/len(y)*SR),'L',np.round(np.percentile(Q,[1,10,50,90,99]),1),'ch %.2f cl %.2f'%(J[:,2].mean(),J[:,3].mean()),'cl<.5 %.2f'%(J[:,3]<.5).mean(),'d',np.round(np.percentile(J[:,4]/44.1,[1,50,99]),1),round(time.time()-t,1))
