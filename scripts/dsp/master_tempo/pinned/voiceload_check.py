from ev import *; from voice import *; from streak import streak; import b3
x=load('/tmp/w/in_rainbow.raw'); 
def band(z,f): return 10*np.log10((env(z,f)**2).mean())
for r in(1.0,.58,1.12):
    y=load(f'/tmp/vl/h{r if r!=.58 else ".58"}.raw'); X,Y=env(x,(200,6000)),env(y,(200,6000)); k=np.arange(4000,min(int(len(X)/r),len(Y))-4000); W=X[(k*r).astype(int)]; W=W-W.mean(); q=max(range(-1500,1500,1),key=lambda q:W@Y[k+q]) if len(k) else 0; y=y[max(0,q*22):] if q>0 else np.pad(y,((-q*22,0),(0,0)))
    a=16; xs=x[a*SR:(a+8)*SR]; o=int(a*SR/r); ys=y[o:o+int(8*SR/r)]
    print(r,'delay ms',q/2,'level per band dB',[round(band(ys,b)-band(xs,b),1) for b in((40,120),(120,250),(250,350),(400,1000),(1000,2500),(2500,5000),(5000,7000))],'streak .4-1k,1-2.5k,2.5-6k',[np.round(streak(xs,ys,r,*b)[:2],1) for b in((400,1000),(1000,2500),(2500,6000))],'pulse',round(pulse(xs,ys,1000,2500),1),'err',np.round(report(xs,ys,r)[9:14],1))
