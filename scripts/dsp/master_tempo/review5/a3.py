from lib import *
import sys,pickle
from multiprocessing import Pool
from scipy.ndimage import uniform_filter1d as uf, maximum_filter1d as mx, minimum_filter1d as mn
from scipy.signal import find_peaks
H=44  # ~1ms
def env(x,W): return uf((x**2).sum(1),W,mode='nearest')[::H]
def loadtr(t,m,v,b): return np.load(f'tr_{t[:3]}_{m}_{v}_{b}.npy')
def f(a):
    t,m=a; r=ref(t); s=SPD[m]; res={}
    B={'bass':(30,150,int(.03*SR),18),'mid':(300,2000,int(.01*SR),18),'high':(3000,16000,int(.006*SR),18)}
    RB={b:bp(r,lo,hi) for b,(lo,hi,W,T) in B.items()}
    RE={b:env(RB[b],B[b][2]) for b in B}
    clk_r=bp(r,9000,None); CR=env(clk_r,44)
    # onsets from ref (mid+high flux)
    e=10*np.log10(uf((bp(r,1500,None)**2).sum(1),132)[::H]+1e-7)
    fl=np.r_[np.zeros(8),e[8:]-e[:-8]]; hi=e>np.percentile(e,60)
    on,_=find_peaks(np.where(mx(hi.astype(int),9)>0,fl,0),height=8,distance=70)
    # tonality of ref for held notes: spectral flatness/crest & low flux in 300-4000
    for v in 'ABC':
        y=load(t,m,v); d={}
        o=loadtr(t,m,v,'mid'); n=len(y)//H; tt=np.arange(n)*H
        lag=np.interp(tt,o[:,0],o[:,1]); med=np.median(o[:,1]); d['med']=med/44.1
        d['t']=tt/SR
        for b,(lo,hi_,W,T) in B.items():
            yb=bp(y,lo,hi_); E=env(yb,W)[:n]; R=RE[b]; fl0=np.percentile(R,50)*10**-1.5
            for nm,tol,l in (('loose',18,med),('tight',5,lag)):
                RT=RE[b]; hiR=mx(RT,2*tol+1);loR=mn(RT,2*tol+1)
                idx=np.clip(((tt*s+l)/H).round().astype(int),0,len(R)-1)
                up=10*np.log10((E+fl0)/(hiR[idx]+fl0)); dn=10*np.log10((loR[idx]+fl0)/(E+fl0))
                ok=(tt*s+l<len(r)-2000)&(tt>3000)&(tt<len(y)-3000)
                d[b,nm,'bump']=np.where(ok,np.maximum(up,0),0).astype('f4'); d[b,nm,'dip']=np.where(ok,np.maximum(dn,0),0).astype('f4')
            d[b,'lev']=10*np.log10(E[ok].mean()/R[idx[ok]].mean())
        # clicks
        C=env(bp(y,9000,None),44)[:n]; hiC=mx(CR,2*25+1); f0=1e-7
        idx=np.clip(((tt*s+med)/H).round().astype(int),0,len(CR)-1)
        d['click']=np.where(ok,np.maximum(10*np.log10((C+f0)/(hiC[idx]+f0)),0),0)
        # attacks
        Y=bp(y,1500,None); Rr=bp(r,1500,None); A=[]
        for p in on:
            rc=p*H; c=int((rc-med)/s); D=1100
            if c<4000 or c>len(y)-6000 or rc<4000 or rc>len(r)-8000: continue
            sg=Rr[rc-200:rc+300]; w=Y[c-200-D:c+300+D]
            nn=2048*2
            cc=irfft(rfft(w,nn,axis=0)*np.conj(rfft(sg,nn,axis=0)),nn,axis=0)[:2*D+1].sum(1)
            ew=np.r_[0,np.cumsum((w**2).sum(1))]; Ew=(ew[500:]-ew[:-500])[:2*D+1]; Es=(sg**2).sum()
            nc=cc/np.sqrt(Ew*Es+1e-9); k=int(np.argmax(cc/np.sqrt(np.maximum(Ew,.25*Es)*Es+1e-9)))
            # second copy 4..25ms away: excess energy vs ref same neighbourhood
            cy=c+k-D
            sl=lambda z,q,lo,hi:((z[q+int(lo*44.1):q+int(hi*44.1)]**2).sum()+1e-6)
            exc_post=10*np.log10(sl(Y,cy,8,30)/sl(Rr,rc,8,30)); exc_pre=10*np.log10(sl(Y,cy,-25,-4)/sl(Rr,rc,-25,-4)+1e-9)
            nc2=nc.copy(); nc2[max(0,k-180):k+180]=0
            # ref self-corr for the same offsets
            wr=Rr[max(rc-200-D,0):rc+300+D]; cr=irfft(rfft(wr,nn,axis=0)*np.conj(rfft(sg,nn,axis=0)),nn,axis=0)[:2*D+1].sum(1)
            self=np.abs(cr/Es); cn=np.abs(cc)/Es; 
            sh=np.zeros(2*D+1); 
            off=np.arange(2*D+1)-k; src=np.clip(off+D,0,2*D); dbl=(cn-mx(self,89)[src]); dbl[np.abs(off)<130]=0
            pk=lambda z,q:uf((z[q-300:q+500]**2).sum(1),44)[44:-44].max()
            A.append((rc/SR,c/SR,(k-D)/44.1,nc[k],10*np.log10(pk(Y,cy)/pk(Rr,rc)),exc_post,exc_pre,dbl.max()))
        d['att']=np.array(A)
        # aligned spectral error: 2048 STFT, min over ref shifts within +-6ms of tracked lag & across channels mono
        ym=y.mean(1); rm=r.mean(1); N=2048; w=np.hanning(N); fr=np.arange(0,N//2+1)*SR/N
        edges=np.r_[30,60,100,150,220,300*1.26**np.arange(0,18)]; edges=edges[edges<17000]
        FB=np.array([(fr>=a)&(fr<b) for a,b in zip(edges[:-1],edges[1:])]).astype(float); FB=FB[FB.sum(1)>0]
        se=[]
        cs=np.arange(4096,len(y)-4096,2048)
        def sp(x,c): return 10*np.log10(np.abs(np.fft.rfft(x[c[:,None]+np.arange(-N//2,N//2)]*w,axis=1))**2@FB.T+1e-3)
        Sy=sp(ym,cs); best=None
        for q in range(-18,19,2):
            rc=np.clip((cs*s+med).astype(int)+q*44,N,len(rm)-N); Sr=sp(rm,rc); Df=Sy-Sr
            er=np.abs(Df).mean(1)
            if best is None: best=er; bd=Df
            else: u=er<best; best=np.where(u,er,best); bd=np.where(u[:,None],Df,bd)
        d['spec_t']=cs/SR; d['spec']=best; d['specD']=bd
        res[v]=d
    return t,m,res
if __name__=='__main__':
    with Pool(4) as p: R={(t,m):x for t,m,x in p.imap(f,[(t,m) for t in TR for m in MO],1)}
    pickle.dump(R,open('r.pkl','wb'))
