import sys;sys.path.insert(0,'.')
from common import *
from scipy.ndimage import median_filter
t=sys.argv[1]
def sg(x,N,times):
    w=np.hanning(N);p=np.pad(x,(N,N));o=[]
    for tt in times:
        a=int(tt*SR)+N-N//2;o.append(abs(np.fft.rfft(p[a:a+N]*w)))
    return np.array(o)
def bands(P,N,nb=36):
    f=np.geomspace(60,14000,nb+1);k=np.round(f*N/SR).astype(int)
    return np.array([np.sqrt((P[:,a:max(b,a+1)]**2).mean(1)) for a,b in zip(k,k[1:])]).T
def best_lag(r,y,s):
    er=env(bp(r,200,8000),3);ey=env(bp(y,200,8000),3);n=min(len(ey),int(len(er)/s))
    w=np.interp(np.arange(n)*s,np.arange(len(er)),er);w-=w.mean()
    return max(range(-60,61),key=lambda k:np.dot(w[100:-100],(ey[:n]-ey[:n].mean())[100+k:n-100+k]))/1000
for c,s in CD.items():
  for v in ['A','B','C','D','E','PV','OLA']:
    r,y=load(t,c,v);L=best_lag(r,y,s);T=np.arange(.3,len(y)/SR-.4,.01);T=T[T*s<len(r)/SR-.4]
    o=[]
    M=lambda x:x.mean(1)
    for N in (512,2048,8192):
        a=20*np.log10(bands(sg(M(r),N,T*s),N)+1e-3);b=20*np.log10(bands(sg(M(y),N,T+L),N)+1e-3)
        m=np.maximum(a,b)>a.max(0)-35; d=(b-a);gain=np.array([np.mean(d[:,i][m[:,i]]) for i in range(d.shape[1])])
        dd=np.abs(d)[m].mean();o.append(f'lsd{N}:{dd:.2f}')
        if N==2048:
            # flutter: fast (<100ms) extra variation of band level difference
            h=d-median_filter(d,(25,1));lo=slice(4,14);mi=slice(14,24);hi=slice(24,36)
            for nm,q in(('lm',lo),('m',mi),('h',hi)):o.append(f'flut_{nm}:{np.std(h[:,q][m[:,q]]):.2f}')
        if N==8192:o.append('eq[%.1f %.1f %.1f %.1f]'%(gain[:5].mean(),gain[5:14].mean(),gain[14:26].mean(),gain[26:].mean()))
    # stereo: per-frame side/mid ratio diff per 3 bands
    for bnm,(lo,hi) in (('st_m',(300,3000)),('st_h',(4000,13000))):
        R=bp(r,lo,hi);Y=bp(y,lo,hi)
        q=lambda Z:20*np.log10(env(Z[:,0]-Z[:,1],25)+1e-5)-20*np.log10(env(Z[:,0]+Z[:,1],25)+1e-5)
        a=q(R);b=q(Y);n=T*1000;d=np.interp(n+L*1000,np.arange(len(b)),b)-np.interp(n*s,np.arange(len(a)),a)
        o.append(f'{bnm}:{d.mean():.1f}±{d.std():.1f}')
    # bass: env error & inst freq error in 35-130
    for lo,hi in((35,130),):
        R=S.hilbert(bp(M(r),lo,hi));Y=S.hilbert(bp(M(y),lo,hi))
        ea=np.sqrt(np.convolve(abs(R)**2,np.ones(1323)/1323,'same'));eb=np.sqrt(np.convolve(abs(Y)**2,np.ones(1323)/1323,'same'))
        iff=lambda Z:np.convolve(np.angle(Z[1:]*np.conj(Z[:-1]))*abs(Z[1:])**2,np.ones(1764),'same')/np.convolve(abs(Z[1:])**2,np.ones(1764),'same')*SR/2/np.pi
        i=(T*s*SR).astype(int);j=((T+L)*SR).astype(int);g=ea[i]>ea.max()*.15
        d=20*np.log10(eb[j]/ea[i])[g];f=(iff(Y)[j]-iff(R)[i])[g]
        o.append(f'bass gain{d.mean():.2f} sd{d.std():.2f} p1:{np.percentile(d,1):.1f} dF{f.std():.2f}Hz')
    print(t[:4],c,v,' '.join(o),flush=True)
