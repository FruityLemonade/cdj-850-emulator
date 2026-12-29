import numpy as np
from new import *; from new import _C
def heal(x,rate,N=2048,ov=4,fsplit=None,dec=0.,klow=200,rad=.6,skw={},hold=0.,guard=False):
    """splice plan as in stretch(); every splice is made in the spectrum: the incoming piece is turned, peak by peak, to meet the outgoing one.
    Between splices frames are copied 1:1 with the same rotation, so the time map is shared by all bands."""
    y1,J=stretch(x,rate,True,**skw); on=_C[next(iter(_C))][2]; n=len(y1); Hh=N//ov; w=np.hanning(N+1)[:-1]
    o=np.array([j[0] for j in J]+[1<<40]); cs=np.r_[0,np.cumsum([j[1] for j in J])].astype(int)
    out=np.zeros((n+2*N,2)); norm=np.zeros(n+2*N); xp=np.pad(x,((N,3*N),(0,0))); k=np.arange(N//2+1); fq=k*SR/N
    la=-10**9; seg=0; R=np.ones(N//2+1,complex); th=np.zeros(N//2+1); u=lambda z:z/np.maximum(np.abs(z),1e-12)
    # output times of attacks
    at=[(int(t),b) for t,_,b in on]; ai=0
    F=lambda s:np.fft.rfft(xp[s+N//2:s+N//2+N]*w[:,None],axis=0)   # frame centred on source sample s
    for i in range(n//Hh):
        c=i*Hh; ns=seg
        while o[ns]+fade0<=c: ns+=1
        A=F(c+cs[ns])
        if ns!=seg:
            B=F(c+cs[seg]); P=(np.abs(A)**2).sum(1)
            pk=np.flatnonzero((P[2:-2]>P[1:-3])&(P[2:-2]>=P[3:-1])&(P[2:-2]>P[:-4])&(P[2:-2]>=P[4:]))+2
            own=pk[np.searchsorted((pk[:-1]+pk[1:])/2,k)] if len(pk) else k
            # smooth the cross term over the peak's main lobe
            C=(B*A.conj()).sum(1); C[1:-1]=C[1:-1]+.5*(C[2:]*-1+C[:-2]*-1)*0; C=u(C)
            th=np.angle((np.exp(1j*th)*C)[own]); seg=ns
        elif dec>0 and (hold==0 or c-la<hold*SR): th=np.sign(th)*np.maximum(0,abs(th)-dec*Hh/SR)
        s=c+cs[seg]
        while ai<len(at) and at[ai][0]<s-N//2: ai+=1
        if ai<len(at) and at[ai][0]<s+rad*N/2:
            t,b=at[ai]; la=c
            if b=='low': th=th*0
            else: th=np.where(fq>klow,0,th)
        y=np.fft.irfft(A*np.exp(1j*th)[:,None],axis=0)*w[:,None]; out[c+N//2:c+N//2+N]+=y; norm[c+N//2:c+N//2+N]+=w*w
    y=(out/np.maximum(norm,.1)[:,None])[N:N+n]
    if fsplit:
        T=int(SR/fsplit*.36)//2*2; y=boxsplit(y,T)[0]+boxsplit(y1,T)[1]
    if guard:       # where the turned version would raise the peak, fade to the plain splice (same time map, so they line up)
        nb=n//64; pk=lambda z:abs(z[:nb*64]).max(1).reshape(nb,64).max(1); a=pk(y); b=pk(y1); hold_=np.zeros(nb); g=0.
        for i in range(nb): g=max(b[max(0,i-7):i+8].max(),g*.9985); hold_[i]=g
        gn=np.minimum(1,1.05*hold_/np.maximum(a,1e-9)); gn=np.array([gn[max(0,i-5):i+6].min() for i in range(nb)]); w5=np.hanning(11)[1:-1]
        gn=np.convolve(np.pad(gn,4,'edge'),w5/w5.sum(),'valid'); y=y*np.interp(np.arange(n),np.arange(nb)*64+32,gn)[:,None]
    return y
fade0=250
B_=dict(al=.0002,cj=.3,be=.006,Lmax=29.)
HV={'H1':dict(skw=B_),'H2':dict(skw=B_,fsplit=1500),'H3':dict(skw=B_,fsplit=1500,dec=15.),'H4':dict(skw=B_,fsplit=600,dec=0.),'H5':dict(skw=B_,fsplit=1500,N=4096,ov=4)}
S3=dict(al=.0002,cj=.3,be=.006,Lmax=29.,wt=(3.,1.5,.8),W0=14,jl=20.)
HV.update({'I1':dict(skw={**S3,'K':20},fsplit=1500),'I2':dict(skw={**S3,'K':12},fsplit=1500,N=3072),'I3':dict(skw=S3,fsplit=1500,N=3072),'I4':dict(skw={**S3,'K':20},fsplit=700)})
S4=dict(al=.0002,cj=.3,be=.03,Lmax=29.,wt=(1.6,1.6,1.),W0=14,jl=20.,K=20)
HV.update({'L1':dict(skw=S4,fsplit=1500),'L2':dict(skw={**S4,'wt':(2.5,2.5,1.)},fsplit=1500),'L3':dict(skw={**S4,'be':.02},fsplit=700)})
S5=dict(al=.0002,cj=.3,be=.02,Lmax=29.,wt=(2.5,1.5,.8),W0=14,jl=20.,K=20)
HV.update({'M1':dict(skw=S5,fsplit=1000,rad=.95),'M2':dict(skw=S5,fsplit=1000,rad=.95,dec=5.,klow=90),'M3':dict(skw=S5,fsplit=1000,rad=.95,dec=0.,klow=0),'M4':dict(skw=S5,fsplit=1000,rad=.95,dec=12.,klow=0)})
S6={**S5,'K':16,'W0':12}
HV.update({'N1':dict(skw=S6,fsplit=1000,rad=.95,dec=12.,klow=0,hold=.7,guard=True),'N2':dict(skw={**S6,'be':.015,'wt':(3.,1.5,.8)},fsplit=1000,rad=.95,dec=25.,klow=0,hold=.7,guard=True)})
HV['O1']=HV['N1']
HV['O2']=dict(skw={**S6,'wt':(3.,1.5,.8)},fsplit=1000,rad=.95,dec=20.,klow=0,hold=.7,guard=True)
for k_,v_ in HV.items(): VAR[k_]=lambda x,r,v_=v_:heal(x,r,**v_)
