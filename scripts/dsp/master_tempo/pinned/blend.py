"""Pinned, fifth version: round 10 wherever there are drums; passages of voices and held notes go through one steady vocoder (350 Hz - 7 kHz and the bass),
with the hats above 7 kHz still pinned. The change-over sits right after a pinned hit, where both paths play the source untouched."""
from voice import *; from lock import lock; from reg import raw
from v1 import strong
GAIN={}
def sections(x,T,thr=(13,13,15),minlen=1.2,ton=.55):
    D=raw(x.sum(1)/2); S=[t for d,h in zip(D,thr) for t,v in d if v>=h]; hi=bands(x,(350,),3.3)[1]; q=tonal(hi,T); TT=np.array(T); e=[0]+list(T)+[len(x)]; o=[]
    S=sorted({int(TT[abs(TT-t).argmin()]) for t in S}) if len(T) else []; S=[0]+S+[len(x)]; c=np.zeros(len(x)//441+2)
    for i,v in enumerate(q): c[int(e[i]//441):int(e[i+1]//441)+1]=v
    for a,b in zip(S,S[1:]):
        if b-a>minlen*SR and c[a//441:b//441].mean()>ton: o.append((a,b))
    return o
def high(x,hi,R,ed,MX,MY,rate,n,cons,ov,fs_=3200,**opt):
    if cons is None: return vpv(hi,R,MX,MY,rate,n,2048,ov,int(2.5*G),66,25*G,**opt)
    a,b=bands(hi,(fs_,),6.); C=[t-16 for t,v in detect(x.sum(1)/2,3000,None,6,cons,.06)]; C=[t for t in C if all(abs(t-r)>30*G for r in R)]; C=[t for i,t in enumerate(C) if i==0 or t-C[i-1]>30*G]    # consonants restart only the band above 3.2 kHz
    return vpv(a,R,MX,MY,rate,n,2048,ov,int(2.5*G),66,25*G,**opt)+vpv(b,sorted(R+C),MX,MY,rate,n,2048,ov,int(2.5*G),66,12*G,**opt)
def blend(x,rate,full=False,opt={},top=7000,hs_=15,cons=None,ov=8,sumlev=None,**kw):
    x=np.asarray(x,float); T=[p[0]-16 for p in pins(x,KB)]; sec=sections(x,T,**kw); ed=sorted({t for s in sec for t in s if 0<t<len(x)}); y=lock(x,rate,**dict(KB,f0=set(ed))); n=len(y)
    if sec:
        R=[t for t in strong(x,(13,hs_)) if all(abs(t-e)>30*G for e in ed)]; R=sorted(R+ed); R=[t for i,t in enumerate(R) if i==0 or t-R[i-1]>30*G or t in ed]; MX,MY=tmap(R,rate,n,25*G); lo,hi=bands(x,(350,),6.)
        v=vpv(lo,ed,MX,MY,rate,n,4096,ov,int(10*G),int(8*G),25*G,lev=False,adv=opt.get('adv',False))+high(x,hi,R,ed,MX,MY,rate,n,cons,ov,**opt)
        if sumlev is not None: v,GAIN[rate]=bandlev(v,x,MX,MY,None if sumlev=='live' else sumlev)
        d=oaconvolve(v-y,firwin(511,top,fs=SR)[:,None],mode='same',axes=0) if top else v-y; W=np.zeros(n)          # below 7 kHz only
        for a,b in sec: W[0 if a==0 else int(a/rate+3*G):n if b>=len(x)-1 else int(b/rate+3*G)]=1
        c=int(12*G); W=np.convolve(np.pad(W,(c,0),'edge'),np.ones(c)/c,'full')[c:c+n]; y=y+W[:,None]*d
    return (y,sec) if full else y
if __name__=='__main__':
    for t in('equazion','energize','stardust','rainbow'):
        x=load(f'/tmp/w/in_{t}.raw'); T=[p[0]-16 for p in pins(x,KB)]; s=sections(x,T); print(t,'voice passages',[(round(a/SR,1),round(b/SR,1)) for a,b in s])
