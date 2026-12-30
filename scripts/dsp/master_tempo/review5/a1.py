from lib import *
from multiprocessing import Pool
def f(a):
    t,m,v=a; y=load(t,m,v); r=ref(t); s=''
    for nm,lo,hi,W in [('full',30,None,1024),('low',30,150,2048),('mid',300,2000,1024),('high',3000,None,1024)]:
        o=track(bp(y,lo,hi),bp(r,lo,hi),SPD[m],W,512,3500)
        o=o[o[:,3]>1e-3*np.median(o[:,3])]
        j=np.abs(np.diff(o[:,1]))>40
        s+=f' | {nm} n>.99 {(o[:,2]>.99).mean():.2f} med {np.median(o[:,2]):.3f} p5 {np.percentile(o[:,2],5):.2f} jumps {j.sum()} lag sd {o[:,1].std()/44.1:.1f} [{o[:,1].min()/44.1:.0f},{o[:,1].max()/44.1:.0f}]'
        np.save(f'tr_{t[:3]}_{m}_{v}_{nm}.npy',o)
    return f'{t[:8]} {m} {v}'+s
if __name__=='__main__':
    with Pool(4) as p:
        for l in p.imap(f,[(t,m,v) for t in TR for m in MO for v in 'ABC']): print(l)
