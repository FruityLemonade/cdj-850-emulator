from ev import *; import lock as L; from mix import KB; from tail import tails; from streak import streak; import concurrent.futures as cf
def q(a):
    t,r,f=a; x=load(f'/tmp/w/in_{t}.raw')[2*SR:10*SR]; L.FAST[0]=f; L.COUNT[:]=[0,0]; y=L.lock(x,r,**dict(KB,ov=4 if f==2 else 8))[:int(len(x)/r)]; z=tails(x,y,r)[0]; p=report(x,y,r); return t,r,f,[z[1],z[4],z[6],p[1],*p[9:17],L.COUNT[1]/(len(x)/SR/r),L.COUNT[0]/(len(x)/SR/r)/1e6]
if __name__=='__main__':
    print('track rate fast(2=bass overlap 4 too) | hats>5 kicks>5 apart peak | err x5 holes | joins/s, M mult-adds x3 per s')
    A={}
    with cf.ProcessPoolExecutor(4) as e:
        for t,r,f,o in e.map(q,[(t,r,f) for r in (.6,.84,1.16) for t in ('equazion','energize','stardust') for f in (0,1,2)]): A.setdefault((r,f),[]).append(o); A.setdefault(('all',f),[]).append(o)
    for (r,f),v in A.items(): print(r,f,' '.join('%6.2f'%k for k in np.nanmean(v,0)),'max',round(max(k[-1] for k in v),1))
