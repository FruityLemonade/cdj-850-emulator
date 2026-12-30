from common import *; from concurrent.futures import ProcessPoolExecutor
# locally aligned spectral comparison, long window (tonal) : dips at peaks, fill in valleys; per region. plus stereo
N=4096;H=441
win=np.hanning(N)
def frames(x,c):
    c=np.asarray(c).astype(int); idx=np.clip(c[:,None]+np.arange(N)-N//2,0,len(x)-1)
    return np.fft.rfft(x[idx]*win[:,None] if x.ndim>1 else x[idx]*win,axis=1)
f=np.fft.rfftfreq(N,1/SR);REG=[(30,150),(150,600),(600,2500),(2500,7000),(7000,15000)]
def cmp(x,y,s):
    ts=np.arange(.3,min(len(y)/SR,len(x)/SR/s)-.3,.05)
    Y=[np.abs(frames(y[:,c],ts*SR)) for c in(0,1)];Ym=np.sqrt((Y[0]**2+Y[1]**2)/2)
    YS=np.abs(frames(y[:,0]-y[:,1],ts*SR))/2
    g=np.arange(0,len(x)/SR,.0025);best=np.full(len(ts),1e9);X=np.zeros_like(Ym);XS=np.zeros_like(Ym)
    G=[]
    sel=(f>100)&(f<8000);w=1/np.sqrt(f[sel])
    for d in np.arange(-.02,.0201,.004):
        c=(ts*s+d)*SR;a=[np.abs(frames(x[:,k],c)) for k in(0,1)];Z=np.sqrt((a[0]**2+a[1]**2)/2)
        q=(np.abs(np.sqrt(Z[:,sel])-np.sqrt(Ym[:,sel]))*w).sum(1);u=q<best
        if u.any(): best[u]=q[u];X[u]=Z[u];XS[u]=(np.abs(frames(x[:,0]-x[:,1],c))/2)[u]
    out=[]
    fr={}
    for i,(lo,hi) in enumerate(REG):
        b=(f>=lo)&(f<hi);x_=X[:,b];y_=Ym[:,b];pw=(x_**2).sum(1);act=pw>pw.max()*1e-3
        mx=x_.max(1,keepdims=True);loc=x_>.3*mx;val=(x_<.1*mx)
        pk=20*np.log10((np.sqrt((y_**2*loc).sum(1))+1e-9)/(np.sqrt((x_**2*loc).sum(1))+1e-9))
        fill=10*np.log10(((y_**2*val).sum(1)+1e-12)/((x_**2*val).sum(1)+1e-12))
        lsd=np.abs(np.log(y_+1e-3)-np.log(x_+1e-3))*8.686;lsd=(lsd*x_).sum(1)/x_.sum(1)
        yS=(YS[:,b]**2).sum(1)/(y_**2).sum(1);xS=(XS[:,b]**2).sum(1)/(x_**2).sum(1)
        st=10*np.log10((yS+1e-4)/(xS+1e-4))
        lev=10*np.log10((y_**2).sum()/(x_**2).sum())
        out.append([np.mean(np.abs(pk[act])),np.mean(pk[act]<-2)*100,np.mean(fill[act]),np.mean(fill[act]>4)*100,np.mean(lsd[act]),np.mean(np.abs(st[act])),lev])
        fr[i]=np.where(act,lsd,0)
    return np.array(out),ts,np.array([fr[i] for i in range(5)])
def job(a):
    t,m=a;x=ref(t);r={}
    for v in 'ABCDE':
        o,ts,fr=cmp(x,out(t,m,v),SP[m]);r[v]=o;r[v+'t']=ts;r[v+'f']=fr
    np.savez(f'sp_{t}_{m}.npz',**r)
if __name__=='__main__':
    np.set_printoptions(precision=2,suppress=True,linewidth=150)
    x=ref('Rainbow in the Sky');d=int(.004*SR);tt=np.arange(len(x))/SR
    print('cols |pk| pk<-2% fill fill>4% lsd stereo lev')
    for n,y in [('id',x),('lp+comb4ms',(x+.5*np.roll(x,d,0))/1.12),('trem30Hz',x*(1+.3*np.sin(2*np.pi*30*tt))[:,None]),('mono20%',x*.8+.2*x[:,::-1])]:
        print(n);print(cmp(x,y,1)[0])
    with ProcessPoolExecutor(3) as p: list(p.map(job,[(t,m) for t in T for m in M]))
    for i in range(5):
      print(REG[i])
      for m in M:
        for v in 'ABCDE':
          print(f'{m:10}{v}',' || '.join(' '.join(f'{q:5.2f}' for q in np.load(f'sp_{t}_{m}.npz')[v][i]) for t in T))
