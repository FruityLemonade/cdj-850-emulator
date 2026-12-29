import sys;sys.path.insert(0,'.')
from common import *
from scipy.ndimage import median_filter
t=sys.argv[1]
exec(open('m2.py').read().split("for c,s in CD")[0].split("t=sys.argv[1]")[1])
def lags(r,y,s,lo=300,hi=9000):
    "local lag (ms) of y vs warped r, 0.6 s windows every .3 s, log-envelope correlation"
    er=np.log(env(bp(r,lo,hi),3)+1e-3);ey=np.log(env(bp(y,lo,hi),3)+1e-3);C=[];L=[]
    for a in range(200,len(ey)-900,300):
        x=np.interp((a+np.arange(600))*s,np.arange(len(er)),er)
        if (a+600)*s>len(er)-10:break
        x=x-x.mean()
        k=[np.corrcoef(x,ey[a+d:a+d+600])[0,1] for d in range(-80,81)]
        C.append((a+300)/1000);L.append(np.argmax(k)-80)
    return np.array(C),np.array(L)
def ons(e):
    L=20*np.log10(e+1e-4);d=L[8:]-L[:-8];d[e[8:]<np.percentile(e,98)*.15]=0
    p,q=S.find_peaks(d,height=5,distance=12);return p+4,q['peak_heights']
if __name__=='__main__':
 for c,s in CD.items():
  for v in ['A','B','C','D','E','OLA']:
    r,y=load(t,c,v);C,L=lags(r,y,s);from scipy.signal import medfilt
    Lm=medfilt(L.astype(float),5);sl=np.polyfit(C,Lm,1)
    o=[f'lag drift {sl[0]:.2f}ms/s range[{L.min()},{L.max()}] sdDetr {np.std(L-np.polyval(sl,C)):.1f}']
    T=np.arange(.4,min(len(y)/SR,len(r)/SR/s)-.6,.01);lg=np.interp(T,C,Lm)/1000
    for N in(512,2048):
        a=20*np.log10(bands(sg(r.mean(1),N,T*s),N)+1e-3);b=20*np.log10(bands(sg(y.mean(1),N,T+lg),N)+1e-3)
        m=np.maximum(a,b)>a.max(0)-35;d=b-a
        o.append(f'lsd{N} {abs(d)[m].mean():.2f}')
        if N==2048:
            h=d-median_filter(d,(25,1))
            o.append('flut '+'/'.join(f'{np.std(h[:,q][m[:,q]]):.2f}' for q in(slice(4,14),slice(14,24),slice(24,36))))
            e=np.where(m,abs(h),0).mean(1);e=np.convolve(e,np.ones(5)/5,'same');i=[]
            ee=e.copy()
            for _ in range(3):
                j=int(ee.argmax());i.append(f'{T[j]:.2f}({ee[j]:.1f})');ee[max(0,j-80):j+80]=0
            o.append('worst '+' '.join(i)+f' p99 {np.percentile(e,99):.2f}')
    for nm,(lo,hi) in(('mid',(300,3000)),('hi',(5000,14000))):
        pr,hr=ons(env(bp(r,lo,hi),1.5));py,hy=ons(env(bp(y,lo,hi),1.5))
        prs=pr/s+np.interp(pr/s/1000,C,Lm)
        far=lambda a,b:np.array([np.min(abs(b-x)) for x in a])
        # strong(>8dB) onsets with no counterpart of any strength in 25ms
        ex=py[(hy>8)&(far(py,prs)>25)];mi=pr[(hr>8)&(far(prs,py)>25)]
        # doubles: two y onsets 12-45ms apart where r has one
        o.append(f'{nm}: extra{len(ex)} miss{len(mi)} of{(hr>8).sum()} ex@{list(np.round(ex[:4]/1000,2))}')
    print(t[:4],c,v,' '.join(o).replace('np.float64',''),flush=True)
