import sys;sys.path.insert(0,'.')
from common import *
t=sys.argv[1]
exec(open('m3.py').read().split("if __name__")[0].split("t=sys.argv[1]\n")[1])
import scipy.signal as S
from scipy.ndimage import median_filter
fc=np.geomspace(63,8000,22)
def modex(x,tmap=None):
    pass
for c,s in CD.items():
  for v in ['A','B','C','D','E','OLA']:
    r,y=load(t,c,v);C,L=lags(r,y,s);Lm=S.medfilt(L.astype(float),5);o=[]
    n=np.arange(400,min(int(len(r)/44.1/s),len(y)/44.1)-600);lg=np.interp(n/1000,C,Lm)
    # band-envelope ratio, sustained frames only (ref envelope moves <3 dB in 60ms) => std of difference & dips
    acc={'lo':[], 'mid':[], 'hi':[]};tim=[]
    for f in fc:
        sos=S.butter(2,[f/2**(1/6),f*2**(1/6)],'band',fs=SR,output='sos');sm=max(6,1500/f)
        a=20*np.log10(env(S.sosfiltfilt(sos,r.mean(1)),sm)+1e-5);b=20*np.log10(env(S.sosfiltfilt(sos,y.mean(1)),sm)+1e-5)
        A_=np.interp(n*s,np.arange(len(a)),a);B_=np.interp(n+lg,np.arange(len(b)),b)
        from scipy.ndimage import maximum_filter1d as mx,minimum_filter1d as mn
        ok=(mx(A_,81)-mn(A_,81)<4)&(A_>A_.max()-25)
        if ok.sum()<500:continue
        d=B_-A_;d=(d-median_filter(d,301))[ok]
        k='lo' if f<250 else 'mid' if f<2000 else 'hi'
        acc[k].append((np.std(d),(d<-3).mean()*100,ok.sum()))
    for k,q in acc.items():
        if q:
            q=np.array(q);w=q[:,2];o.append(f'{k}: sustSD {np.average(q[:,0],weights=w):.2f} dips>3dB {np.average(q[:,1],weights=w):.1f}%')
    # bass 35-130: dip events
    def be(x): return 20*np.log10(env(bp(x.mean(1),35,130),8)+1e-5)
    a=be(r);b=be(y);A_=np.interp(n*s,np.arange(len(a)),a);B_=np.interp(n+lg,np.arange(len(b)),b);d=np.where(A_>A_.max()-12,B_-A_,0)
    ev=[];dd=d.copy()
    for _ in range(3):
        j=int(dd.argmin());ev.append(f'{(n[j]+lg[j])/1000:.2f}({dd[j]:.1f})');dd[max(0,j-150):j+150]=0
    o.append(f'bass sd {d[A_>A_.max()-12].std():.2f} dip '+' '.join(ev))
    print(t[:4],c,v,' '.join(o),flush=True)
