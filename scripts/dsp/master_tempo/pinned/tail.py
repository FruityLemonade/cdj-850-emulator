"""Big misses: every hit a more sensitive detector finds, and how far bass and top of the same kick come apart."""
from ev import *; from lock import lock,detect,pins,DEF; import concurrent.futures as cf, sys
def ofs(x,y,r,b,T):
    X,Y=env(x,b),env(y,b); O=[];Q=[]
    for t in T:
        i=t/22; o=t/r/22
        if i<200 or o<300 or o+300>len(Y) or i+200>len(X): O.append(np.nan);Q.append(0);continue
        a,c=(40,90) if b[1]<500 else (16,50); s=X[int(i)-a:int(i)+c]; s=s-s.mean(); best=-1
        for d in range(-60,61):
            z=Y[int(o)+d-a:int(o)+d+c]; z=z-z.mean(); v=(s@z)/np.sqrt((s@s)*(z@z)+1e-15)
            if v>best: best=v;k=d
        O.append(k/2);Q.append(best)
    return np.array(O),np.array(Q)
def tails(x,y,r):
    m=x.sum(1)/2; H=[t for t,_ in detect(m,5000,None,8,5,.06,60)]; K=[t for t,_ in detect(m,None,140,12,5,.12,90)]; o=[]
    a,q=ofs(x,y,r,(5000,14000),H); a=a[q>.8]; a=a-np.median(a); o+=[np.sqrt((a**2).mean()),(abs(a)>5).mean()*100,(q>.8).mean()*100]
    kl,q1=ofs(x,y,r,(40,140),K); kh,q2=ofs(x,y,r,(1500,9000),K); ok=np.isfinite(kl); kl=kl-np.nanmedian(kl); kh=kh-np.nanmedian(kh); g=ok&(q1>.8); o+=[np.sqrt((kl[g]**2).mean()),(abs(kl[g])>5).mean()*100,g.mean()*100]; g=g&(q2>.7); o+=[(abs(kl-kh)[g]>5).mean()*100]
    return o,H,K,kl,q1
HT='hat rms, >5ms %, recognised % | kick rms, >5ms %, recognised % | bass-top apart >5ms %'
TR=('equazion','energize','stardust','rainbow')
def job(a):
    t,r,C=a; x=load(f'/tmp/w/in_{t}.raw')[:int(SR*(9*max(r,1)))]; o={}
    for n,k in C.items():
        y=slim(x,r) if k is None else lock(x,r,**k); o[n]=tails(x,y[:int(len(x)/r)],r)[0]+list(report(x,y,r))
    return t,r,o
if __name__=='__main__':
    ns={}; exec(open(sys.argv[1]).read(),ns); C=ns['C']; RT=eval(sys.argv[2]); R={}
    with cf.ProcessPoolExecutor(4) as e:
        for t,r,o in e.map(job,[(t,r,C) for r in RT for t in TR]):
            for n,v in o.items(): R.setdefault((r,n),[]).append(v); R.setdefault(('all',n),[]).append(v)
    print(HT,'||',HD)
    for r in list(RT)+['all']:
        for n in C: v=np.mean(R[(r,n)],0); print(f'{r!s:5}{n:8}',' '.join('%5.1f'%q for q in v[:7]),'||',' '.join('%6.2f'%q for q in v[7:]))
