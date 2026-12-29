import algs; from algs import *; from scipy.signal import welch
cap={}
o1,o2=algs.wsola2,algs.pv2
def w2(*a,**k): r=o1(*a,**k); cap['hi']=r[0]; return r
def p2(*a,**k): r=o2(*a,**k); cap['lo']=r[0]; return r
algs.wsola2,algs.pv2=w2,p2
B=lambda z:sosfilt(butter(4,[120,180],'band',fs=SR,output='sos'),z.sum(1))[SR:-SR]
P=lambda z:10*np.log10((B(z)**2).mean())
C=lambda u,v:float((B(u)*B(v)).mean()/np.sqrt((B(u)**2).mean()*(B(v)**2).mean()))
for t in('equazion','energize','stardust'):
    x=load(f'in_{t}.raw')[:30*SR]; l,h=split(x,150)
    for r in(1.06,49/55):
        algs.hybrid2(x,r,fc=150); a,b=cap['lo'],cap['hi']; n=min(len(a),len(b)); a,b=a[:n],b[:n]
        print(t,round(r,2),'low alone %+.2f high alone %+.2f sum %+.2f dB vs source; band agreement source %.2f output %.2f'%(P(a)-P(l),P(b)-P(h),P(a+b)-P(x),C(l,h),C(a,b)))
