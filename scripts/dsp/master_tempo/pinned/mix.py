"""Pinned, third version: between two hits, held notes and voices go through an unbroken vocoder (350 Hz - 3.5 kHz), everything else through splices.
Both paths share the same pins and play the source untouched right after each pin, so the change-over there is seamless."""
from lock import *; import lock as L; from tonal import split
KB=dict(DEF,how=('pv','fill'),fc=(350,),N=(4096,512),g=(10.,2.5),F=(8.,1.5),ov=8,sl=5.,steer=20.,lev=25.,slo=3.,th=(5,5,4),rel=(.08,.07,.04))
def tonal(hi,P,fc=3500):
    """share of steady energy in each stretch between pins"""
    b=bands(hi,(fc,),6.)[0]; t=split(b,beta=1.5); e=lambda z:np.cumsum(np.pad((z**2).sum(1),(1,0))); a,c=e(b),e(t); r=b-t; d=e(r); T=[p for p in P]+[len(hi)]; T=[0]+T
    o=[]
    for i in range(len(T)-1):
        s0=min(T[i]+int(12*G),len(hi)-1) if i else 0; s1=T[i+1]-int(5*G); s1=max(s1,s0+1); q=(c[s1]-c[s0]); v=d[s1]-d[s0]; o.append(q/(q+v+1e-9))
    return np.array(o)
def mix(x,rate,full=False,thr=(.62,.72),force=None,mth=8.,fm=3500):
    k=KB; x=np.asarray(x,float); P=pins(x,k); T=[p[0]-16 for p in P]; n=int(len(x)/rate)-SR//2; MX,MY=tmap(T,rate,n,k['V']*G); V=k['V']*G
    lo,hi=bands(x,(350,),k['steep']); log=[]; g=2.5*G; F=int(1.5*G)
    kf=dict(Lm=k['Lm'],W=k['W'],slack=k['sl'],pen=k['pen']); ya=fill(hi,T,rate,n,g,F,V,log=log,**kf)
    ref=(np.array([q[0] for q in sorted(log)]),np.array([q[1] for q in sorted(log)])); own0=[t for t,p in zip(T,P) if 0 in p[1]]
    yl=pv(lo,own0,MX,MY,rate,n,4096,8,10*G,int(8*G),V,ref=ref,steer=k['steer'],sf=k['sf'],slo=k['slo'])
    ton=tonal(hi,T); w=np.zeros(len(ton)); on=False
    for i,q in enumerate(ton): on=q>(thr[0] if on else thr[1]); w[i]=on
    if force is not None: w[:]=force
    W=np.zeros(n); E=[0]+[int(t/rate+3*G) for t in T]+[n]
    for i in range(len(w)): W[max(0,min(n,E[i])):max(0,min(n,E[i+1]))]=w[i]
    c=int(12*G); W=np.convolve(np.pad(W,(c,0),'edge'),np.ones(c)/c,'full')[c:c+n]     # change over in the 12 ms after a pin
    if w.any():
        m=x.sum(1)/2; strong=np.array([t for t,v in detect(m,250,2500,8,mth,.15)]+[-1e9]); own1=[t for t in T if abs(strong-16-t).min()<20*G]
        mb,tb=bands(hi,(fm,),6.); yb=pv(mb,own1,MX,MY,rate,n,2048,8,g,F,V,jit=.5)+fill(tb,T,rate,n,g,F,V,**kf); yh=ya+W[:,None]*(yb-ya)
    else: yh=ya
    y=yl+yh; f=350; h=firwin(1025,[f*.6,f*1.55],pass_zero=False,fs=SR); X=oaconvolve(x,h[:,None],mode='same',axes=0); Y=oaconvolve(y,h[:,None],mode='same',axes=0); Wn=int(k['lev']*G)
    ma=lambda e:np.convolve((e**2).sum(1),np.ones(Wn)/Wn,'same'); a=ma(X); b=ma(Y); q=np.clip(np.interp(np.arange(len(y)),MX,MY).astype(int),0,len(x)-1); gg=np.clip(np.sqrt((a[q]+1e-8)/(b+1e-8)),.8,1.8); gg=np.convolve(gg,np.ones(400)/400,'same'); y=y+(gg-1)[:,None]*Y
    return (y,T,ton,W) if full else y
if __name__=='__main__':
    from ev import load
    for t in('equazion','energize','stardust','rainbow'):
        x=load(f'/tmp/w/in_{t}.raw')
        for a,b in((0,12),(16,30)):
            z=x[a*SR:b*SR]; hi=bands(z,(350,),3.3)[1]; T=[p[0]-16 for p in pins(z,KB)]; d=np.diff([0]+T+[len(z)])/SR; q=tonal(hi,T); i=np.argsort(q); c=np.cumsum(d[i])/d.sum(); print(t,a,b,'time-weighted 10/25/50/75/90 %:',np.round([q[i][np.searchsorted(c,p)] for p in(.1,.25,.5,.75,.9)],2),'pins/s',round(len(T)/(b-a),1))
