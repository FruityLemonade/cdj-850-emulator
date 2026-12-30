"""apply to slim key shifts; how far the tone balance is from the original, and what happens to the drums"""
import sys; sys.path.insert(0,'/tmp/coder'); sys.path.insert(0,'/tmp/w')
from formant import *; from mets import *; import concurrent.futures as cf
from scipy.signal import resample_poly
V={'off':None,'q3':dict(q=3,lo=150),'v2a':dict(q=3,lo=150,level=200.),'v2b':dict(q=3,lo=150,level=200.,hi=4000),'v2c':dict(q=3,lo=150,level=200.,hi=4000,mx=6,tau=30.),'v2d':dict(q=3,lo=150,level=200.,hi=5000,mx=6,tau=25.,k=1.2)}
def job(a):
    t,m=a; r,u,d=(55/49,49,55) if m=='up' else (49/55,55,49)
    x=load(f'/tmp/w/in_{t}.raw')[:SR*36]; y=resample_poly(load(f'/tmp/slim/c_{t}_{m}.raw')[:int(SR*34*r)],u,d,axis=0); at=[int(q[0]) for q in merge(onsets(x))]; o=[]
    for n,k in V.items():
        z,G=(y,np.zeros((9,9))) if k is None else fix(y,r,info=True,**k)
        np.save(f'/tmp/fm/{t}_{m}_{n}.npy',z.astype(np.float32))
        # third-octave tone balance over 90 ms, against the original at the same time
        N=4096; f=np.fft.rfftfreq(N,1/SR); c=np.arange(SR,33*SR,2205); w=np.hanning(N); P=lambda s:abs(np.fft.rfft(s.sum(1)[c[:,None]+np.arange(N)-N//2]*w,axis=1))**2
        A,B=P(x),P(z); e=[]
        for cf_ in 250*2**(np.arange(0,14)/3): q=(f>=cf_*2**(-1/6))&(f<cf_*2**(1/6)); e.append(10*np.log10((B[:,q].sum(1)+1e-3)/(A[:,q].sum(1)+1e-3)))
        e=np.array(e); 
        # attack sharpness: 5 ms after / 20 ms before, above 2 kHz
        h=sosfiltfilt(butter(3,2000,'high',fs=SR,output='sos'),z.sum(1))**2; h0=sosfiltfilt(butter(3,2000,'high',fs=SR,output='sos'),x.sum(1))**2
        def sh(h): C=np.cumsum(h); return np.array([max(10*np.log10((C[p+440]-C[p]+1e-6)/((C[p-200]-C[p-1080])/2+1e-6)) for p in range(i-300,i+800,64)) for i in at if SR<i<33*SR])
        q=(f>3000)&(f<8000); wob=np.std(10*np.log10((B[:,q].sum(1)+1e-3)/(A[:,q].sum(1)+1e-3))); v=(f>250)&(f<4000); lev=10*np.log10(B[:,v].sum()/A[:,v].sum())
        o.append((wob,lev,np.median(abs(e)),sh(h).mean()-sh(h0).mean(),abs(G).mean(),np.abs(np.diff(G,axis=0)).mean(),abs(z).max()))
    return t,m,o
if __name__=='__main__':
    R=[]
    with cf.ProcessPoolExecutor(4) as e:
        for t,m,o in e.map(job,[(t,m) for t in('rainbow','stardust','equazion','energize') for m in('up','down')]):
            R.append(o); print(t,m); [print('  %-7s wobble 3-8k %.2f level %+.2f tone err %.2f dB  attack %+.2f dB  mean gain %.1f  gain step %.2f  peak %.2f'%(n,*v)) for n,v in zip(V,o)]
