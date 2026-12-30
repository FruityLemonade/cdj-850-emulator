from ev import *; import lock as L; from v1 import *; from blend import blend
S=dict(A=lambda x,r:blend(x,r),final=lambda x,r:(L.FAST.__setitem__(0,1),blend(x,r,cons=7,ov=4))[1])
def ons(x,y,r):
    m=x.sum(1)/2; T=[t for t,v in detect(m,3000,None,6,7,.06)]; X,Y=env(x,(3200,9000)),env(y,(3200,9000)); d=[]
    for t in T:
        i=t//22; o=int(t/r/22)
        if i<100 or i+60>len(X) or o<300 or o+300>len(Y): continue
        rise=lambda E,q:np.convolve(E,np.ones(5)/5,'valid')
        a=X[i-10:i+24]; b=Y[o-24:o+40]; f=lambda E:np.max(np.convolve(E,np.ones(6)/6,'valid')[12:]-np.convolve(E,np.ones(6)/6,'valid')[:-12]); d.append(20*np.log10(max(f(b),1e-6)/max(f(a),1e-6)))
    return [np.median(d),np.percentile(d,10),len(d)]
def q(a):
    r,s,n=a; x=load('/tmp/w/in_rainbow.raw')[s*SR:(s+8)*SR]; y=S[n](x,r)[:int(len(x)/r)]; o=ons(x,y,r)
    for lo,hi in((400,1000),(1000,2500),(2500,7000)): o+=list(streak(x,y,r,lo,hi)[:2])
    for lo,hi in((1000,2500),(2500,6000)): o.append(pulse(x,y,lo,hi))
    for b in((250,350),(300,1000),(1000,2500),(4000,8000)): o.append(10*np.log10((env(y,b)**2).mean()/(env(x,b)**2).mean()))
    return r,s,n,o+list(report(x,y,r)[9:17])
if __name__=='__main__':
    print('r start name | consonant attack dB median, worst 10% , n | streak mean,p95 x3 | pulse x2 | level 250-350 .3-1k 1-2.5k 4-8k | err x5 holes')
    with cf.ProcessPoolExecutor(4) as e:
        for r,s,n,o in e.map(q,[(r,s,n) for r,s in eval(sys.argv[1]) for n in S]): print('%.2f'%r,s,f'{n:6}',' '.join('%5.1f'%v for v in o),flush=True)
