import algs2,sys; from algs import *; from mets import *; import concurrent.futures as cf
def job(t):
    x=load(f'in_{t}.raw')[:30*SR]; on=merge(onsets(x)); low=[int(q[0]) for q in on if q[2]=='low']; o=[]
    for r in(.8,1.25):
        for nm,f in(('C',lambda:wsola2(x,r,on,wp=10)[0]),('1',lambda:algs2.cand1(x,r)),('2',lambda:algs2.cand2(x,r))):
            x0=x.copy(); y=f(); T,C=timing(x,y,r,0,low,40); lag=int(np.median(T)*SR/1000); T=T-np.median(T); q=np.percentile(T,[5,95])
            o.append(f'{t:9} {r} {nm} len {len(y)/SR-len(x)/SR/r:.2f} err '+' '.join('%5.1f'%v for v in dist(x,y,r,lag))+' kick p5-95 %.1f match %.3f lvl '%(q[1]-q[0],C.mean())+' '.join('%5.2f'%v for v in level(x,y))+' peak %+.1f dB'%(20*np.log10(abs(y).max()/abs(x).max()))+(' same' if (x0==x).all() and (nm=='C' or (y==(algs2.cand1 if nm=='1' else algs2.cand2)(x,r)).all()) else ' DIFF'))
    return o
if __name__=='__main__':
    x=load('in_stardust.raw')[:8*SR]
    for f in(algs2.cand1,algs2.cand2): y=f(x,1.); print('rate 1: max err',abs(y[SR//2:-SR//2]-x[SR//2:len(y)-SR//2]).max(),np.isfinite(y).all())
    with cf.ProcessPoolExecutor(3) as e:
        for o in e.map(job,('equazion','energize','stardust')): print('\n'.join(o))
