"""Pinned, fourth version: hits stay pinned (round 10 version). A passage without drums is handed to slim, started exactly at the last hit;
one last splice, placed where it matches best, brings it back onto the exact place before the next hit. Both ends then join the pinned path
where it plays the source untouched, so there is no seam."""
from ev import *; from mix import *; from reg import raw; from lock import lock
def sections(x,T,thr=(13,13,15),minlen=1.2,ton=.55):
    D=raw(x.sum(1)/2); S=[t for d,h in zip(D,thr) for t,v in d if v>=h]; hi=bands(x,(350,),3.3)[1]; q=tonal(hi,T); TT=np.array(T); e=[0]+list(T)+[len(x)]; o=[]
    S=sorted({int(TT[abs(TT-t).argmin()]) for t in S}) if len(T) else []; S=[0]+S+[len(x)]; c=np.zeros(len(x)//441+2)
    for i,v in enumerate(q): c[int(e[i]//441):int(e[i+1]//441)+1]=v
    for a,b in zip(S,S[1:]):
        if b-a>minlen*SR and c[a//441:b//441].mean()>ton: o.append((a,b))
    return o
def corr(a,b): return (a@b)/np.sqrt((a@a)*(b@b)+1e-12)
def duo(x,rate,full=False,maxcost=.5,**kw):
    x=np.asarray(x,float); T=[p[0]-16 for p in pins(x,KB)]; sec=sections(x,T,**kw); ed={t for s in sec for t in s}
    y=lock(x,rate,**dict(KB,f0=ed)); n=len(y); w=int(.02*SR); F=int(.012*SR); used=[]; h=firwin(255,1000,pass_zero=False,fs=SR); L=[]
    for a,b in sec:
        end=b>=len(x)-1; oa=int(round(a/rate)); ob=n if end else int(round(b/rate)); s=x[a:min(len(x),b+int(.3*SR))]; z=slim(np.pad(s,((0,int(.4*SR)),(0,0))),rate)[:ob-oa]; L0=len(z)
        if len(y)<oa+L0: L0=len(y)-oa; z=z[:L0]
        if not end:                                            # the same passage run backwards from the next hit; change over where it hurts least
            sb=x[max(0,a-int(.3*SR)):b]; pad=np.zeros((int(.4*SR),2)); zb=slim(np.vstack([sb[::-1],pad]),rate)[:L0][::-1]
            za,ea=z.sum(1),zb.sum(1); zh,eh=oaconvolve(za,h,mode='same'),oaconvolve(ea,h,mode='same'); lo=int(.03*SR); hi=L0-int(.018*SR)-w; st=8; ps=np.arange(lo,hi,st)
            def ms(p,q):
                c=lambda v:np.cumsum(np.pad(v,(1,0))); k_=lambda v:c(v)[ps+w]-c(v)[ps]; ab,aa,bb=k_(p*q),k_(p*p),k_(q*q); return ab/np.sqrt(aa*bb+1e-12),aa+bb
            r1,e1=ms(za,ea); r2,e2=ms(zh,eh); J=(1-r1)*np.sqrt(e1/e1.mean())+(1-r2)*np.sqrt(e2/e2.mean()); q=int(ps[J.argmin()]); L.append((round(float(r1[J.argmin()]),2),round(float(J.min()),2))); 
            if J.min()>maxcost: continue                        # no good place: the pinned version keeps this passage
            used.append((a,b)); r=np.clip(corr(za[q:q+w],ea[q:q+w]),-.2,1); c=q+(w-F)//2
            u_=.5-.5*np.cos(np.pi*(np.arange(F)+.5)/F); g=1/np.sqrt(u_*u_+(1-u_)**2+2*u_*(1-u_)*r); z=z.copy(); z[c:c+F]=(z[c:c+F]*(1-u_)[:,None]+zb[c:c+F]*u_[:,None])*g[:,None]; z[c+F:]=zb[c+F:]
        c0=0 if a==0 else int(.006*SR); c1=L0 if end else L0-int(.0055*SR); f=int(.003*SR); W=np.zeros(L0); W[c0:c1]=1
        W=np.convolve(np.pad(W,(f,f),'edge'),np.ones(f)/f,'same')[f:-f] if not(a==0 and end) else W
        y[oa:oa+L0]+=W[:,None]*(z-y[oa:oa+L0])
    return (y,used,L) if full else y
if __name__=='__main__':
    x=load('/tmp/w/in_rainbow.raw')[16*SR:20*SR]; z=slim(x,.84); print('slim starts untouched:',abs(z[:800]-x[:800]).max())
    import concurrent.futures as cf
    def j(a):
        t,r=a; y,s,L=duo(load(f'/tmp/w/in_{t}.raw')[:32*SR],r,True); return t,r,s,L
    with cf.ProcessPoolExecutor(4) as e:
        for t,r,s,L in e.map(j,[(t,r) for t in('equazion','stardust','rainbow') for r in(.84,1.16)]): print(t,r,'share of time in slim',round(sum(b-a for a,b in s)/SR/32,2),'n',len(s),'lengths',[round((b-a)/SR,1) for a,b in s],'match, cost (0 = perfect, 2 = bad)',L)
