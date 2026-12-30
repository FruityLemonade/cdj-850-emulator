from common import *; import sys; from scipy.ndimage import maximum_filter1d,minimum_filter1d
from scipy.signal import resample_poly
from concurrent.futures import ProcessPoolExecutor
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fc=[50,63,80,100,160,250,400,630,1000,1600,2500,4000,6300,10000]
def envs(x):
    n=len(x)//88*88; X=np.fft.fft(x[:n],axis=0,n=n); fr=np.arange(n)*SR/n; M_=n//88; o=[]
    for f0 in fc:
        g=np.exp(-.5*(np.log(np.maximum(fr,1)/f0)/np.log(1.13))**2);g[n//2:]=0
        lo=np.searchsorted(fr,f0/1.6);hi=np.searchsorted(fr,min(f0*1.6,SR/2));K=max(int(np.ceil((hi-lo)/M_)),1)*M_
        B_=np.zeros((K,2),complex);B_[:hi-lo]=X[lo:hi]*g[lo:hi,None]
        z=np.fft.ifft(B_,axis=0)*K/n;p=(abs(z)**2).mean(1);q=K//M_
        p=gaussian_filter1d(p,.004*SR/88*q)[::q];o.append(10*np.log10(p+1e-10))
    return np.array(o)
def flaws(R,Y,s,md):
    t=np.arange(Y.shape[1])*88/SR;W=11 # +-10ms... in 2ms steps
    src=(t*s+md)/(88/SR);i=np.arange(R.shape[1]);d=[];b=[]
    for k in range(len(fc)):
        lo=np.interp(src,i,minimum_filter1d(R[k],W+4));hi=np.interp(src,i,maximum_filter1d(R[k],W+4));act=hi>np.percentile(R[k],95)-20
        act[:150]=0;act[-150:]=0
        d.append(np.mean((Y[k]<lo-3)[act])*100);b.append(np.mean((Y[k]>hi+3)[act])*100)
    return d,b
def job(t):
    x=ref(t);R=envs(x);res=[]
    if t[0]=='R':
        n=len(x);tt=np.arange(n)/SR
        for nm,y in [('id',x),('trem',x*(1+.4*np.sin(2*np.pi*8*tt))[:,None]),('lowband late 8ms',x+np.roll(bp(x,30,600),353,0)-bp(x,30,600))]:
            res.append((t,'VAL',nm,flaws(R,envs(y),1,0)))
    for m in M:
        for v in 'ABCDE':
            L=np.load(f'lag_{t}_{m}.npz')[f'{v}2'];md=np.nanmedian(L[1][L[2]>.8])/1000
            res.append((t,m,v,flaws(R,envs(out(t,m,v)),SP[m],md)))
    return res
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p: res=sum(p.map(job,T),[])
    print('dip%/bump% per third-oct',fc)
    for t,m,v,(d,b) in res: print(f'{t[:5]} {m:9} {v:4}','dip',' '.join(f'{q:4.1f}' for q in d),f'| {np.mean(d):.1f} || bump',' '.join(f'{q:4.1f}' for q in b),f'| {np.mean(b):.1f}')
    print('band desync variation (sd ms of low-vs-mid, mid-vs-high)')
    for m in M:
      for v in 'ABCDE':
        o=[]
        for t in T:
          D=np.load(f'lag_{t}_{m}.npz');g=lambda i:np.where((D[f'{v}{i}'][2]>.85),D[f'{v}{i}'][1],np.nan)
          for a,b in((0,2),(1,3),(2,3)):
            q=g(a)-g(b);q=q[np.isfinite(q)];q=q-np.median(q);o.append(f'{np.mean(abs(q)>5)*100:3.0f}%')
        print(m,v,' '.join(o))
    print('Stardust stereo >7k: side/mid dB, L/R corr')
    f=lambda z:(lambda h:(round(10*np.log10(((h[:,0]-h[:,1])**2).sum()/((h.sum(1))**2).sum()),2),round(np.corrcoef(h.T)[0,1],3)))(bp(z,7000,15000))
    print('ref',f(ref('Stardust')));[print(m,v,f(out('Stardust',m,v))) for m in M for v in 'ABCDE']
    sys.stdout.flush()
    # plots
    ex=[('Stardust','key_down2',18.82,(900,4000)),('Stardust','tempo+6%',17.42,(900,4000)),('Energize','tempo+6%',31.07,(900,4000)),('Energize','key_down2',21.22,(900,4000)),('Equazion 4','key_up2',31.36,(900,4000)),('Stardust','key_down2',37.4,(7000,15000))]
    fig,ax=plt.subplots(6,6,figsize=(20,16))
    for r,(t,m,c,b) in enumerate(ex):
        s=SP[m]; c0=c if 'key' in m else c*s; ts=c0/s
        w=.12;x=ref(t)
        def E(z,cc):
            i=int(cc*SR);q=z[max(0,i-9000):i+9000];e=np.sqrt(gaussian_filter1d((bp(q,*b)**2).mean(1),60));return (np.arange(len(q))-9000)/SR*1000,e
        a,e=E(x,c0);mx=e.max();ax[r,0].plot(a/s,e,'k');ax[r,0].set_title(f'REF {t} {m} src{c0:.2f}')
        for j,v in enumerate('ABCDE'):
            a2,e2=E(out(t,m,v),ts);ax[r,j+1].plot(a/s,e,'0.7');ax[r,j+1].plot(a2,e2);ax[r,j+1].set_title(v+f' {b}')
        for q in ax[r]: q.set_xlim(-130,130);q.set_ylim(0,mx*1.2)
    plt.tight_layout();plt.savefig('ex.png',dpi=55)
