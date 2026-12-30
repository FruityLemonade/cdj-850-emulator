from m1 import *; from tail import tails; from mix import mix
V=dict(slim=lambda x,r:slim(x,r),split=lambda x,r:lock(x,r,**B),mix=lambda x,r:mix(x,r,thr=(.5,.6)),mixall=lambda x,r:mix(x,r,force=1.))
def j2(a):
    r,t=a; s=15 if t=='rainbow' else 1; x=load(f'/tmp/w/in_{t}.raw')[s*SR:s*SR+int(9*SR*max(r,.8))]; O=[]
    for n in V:
        y=V[n](x,r)[:int(len(x)/r)]; o=[]
        for lo,hi in((400,1000),(1000,2500),(2500,7000)): o.append(streak(x,y,r,lo,hi)[0])
        q=tails(x,y,r)[0]; z=report(x,y,r); o+=[q[1],q[4],q[6],z[1]]
        for b in((300,1000),(1000,2500),(4000,8000)): o.append(10*np.log10((env(y,b)**2).mean()/(env(x,b)**2).mean()))
        O.append(o+z[9:17])
    return r,t,O
if __name__=='__main__':
    print('r track name | streak .4-1k 1-2.5k 2.5-7k | hats>5 kicks>5 apart | peak | level .3-1k 1-2.5k 4-8k | err x5 holes')
    A={}
    with cf.ProcessPoolExecutor(4) as e:
        for r,t,O in e.map(j2,[(r,t) for r in eval(sys.argv[1]) for t in ('rainbow','equazion','stardust','energize')]):
            for n,o in zip(V,O): print(r,t[:7],f'{n:7}',' '.join('%5.1f'%v for v in o)); A.setdefault((r,n),[]).append(o)
    for (r,n),v in A.items(): print(r,'ALL    ',f'{n:7}',' '.join('%5.1f'%q for q in np.nanmean(v,0)))
