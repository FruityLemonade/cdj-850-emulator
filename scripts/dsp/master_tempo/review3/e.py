from c import *
from concurrent.futures import ProcessPoolExecutor
import pickle
t0,V,PAD,PER,R=pickle.load(open('r.pkl','rb'))
h=.0025;t=np.arange(.3,39.2,h)
BB=[(35,75),(75,150),(200,450),(450,900),(900,1800),(1800,3600),(3600,7500)]
def feats(x,pos):
    e=[]
    for lo,hi in BB:
        z=S.sosfiltfilt(S.butter(3,[lo,hi],'bp',fs=sr,output='sos'),x)**2
        lp=S.butter(2,12 if hi<=150 else 45,fs=sr,output='sos');z=np.maximum(S.sosfiltfilt(lp,z),1e-10)
        e.append(10*np.log10(np.interp(pos,np.arange(len(z)),z)))
    y=S.sosfiltfilt(S.butter(4,[700,4000],'bp',fs=sr,output='sos'),x);n=1323;f0=[];cf=[]
    for p in pos[::2]:
        p=int(p);a=y[max(0,p-n//2):p+n//2]*np.hanning(min(p+n//2,len(y))-max(0,p-n//2))
        F=np.fft.rfft(a,8192);r=np.fft.irfft(abs(F)**2);r/=r[0]+1e-20
        q=r[73:245];q=q/(1-np.arange(73,245)/n*0.9);j=int(q.argmax())
        d=0
        if 0<j<len(q)-1:u,v,w=q[j-1:j+2];d=.5*(u-w)/(u-2*v+w)
        f0.append(sr/(73+j+d));cf.append(q[j])
    return np.array(e),np.array(f0),np.array(cf)
def job(a):
    c,l=a;x=load(c,l).mean(1);p=R[a]['map'];return a,feats(x,(t+np.polyval(p,t))/SP[c]*sr)
def rj(_):return feats(ref.mean(1),t*sr)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as e:
        r=e.submit(rj,0);F=dict(e.map(job,[(c,l) for c in CASES for l in 'ABCDE']));r=r.result()
    E0,f0,c0=r;W=20 # 100ms segs@... 
    K=40;sh=range(-8,9)
    Vq=np.interp(t,t0,V)>.5;Pq=np.interp(t,t0,PER)>.5;Dq=np.interp(t,t0,PAD)>.5
    out={}
    print('envelope err dB per band (vocals)| pad | worst 5%% vocal 450-3600 | f0 abs cents med/p90, frac>50c, conf ref/out')
    for k,(E,f,cf) in F.items():
        segs=range(16,len(t)-K-16,K);er=[];fe=[]
        for i in segs:
            D=[np.sqrt(((E[:,i+s:i+s+K]-E0[:,i:i+K])**2).mean(1)) for s in sh]
            D=np.array(D);b=D[:,2:6].mean(1).argmin();er.append(np.r_[D[:,:2].min(0),D[b][2:]])
            s=sh[b]//2;ii=slice(i//2,(i+K)//2);jj=slice(i//2+s,(i+K)//2+s)
            ok=c0[ii]>.75
            fe.append(np.where(ok,abs(1200*np.log2(f[jj]/f0[ii])),np.nan))
        er=np.array(er);fe=np.array(fe);si=np.array(list(segs))+K//2;v=Vq[si]
        w=er[:,3:6].mean(1);fv=fe[v];fv=fv[~np.isnan(fv)]
        fr=np.nanmean(fe>50,axis=1);out[k]=(t[si],er,fe)
        top=[ '%.1f(%.1f)'%(t[si[q]]/SP[k[0]],w[q]) for q in np.argsort(-w*v)[:6]]
        print('%-9s %s'%k,np.round(er[v].mean(0),2),'pad',np.round(er[Dq[si]].mean(0),1),'perc',np.round(er[Pq[si]].mean(0)[[0,1,6]],1),'p95 %.2f'%np.percentile(w[v],95),'| f0 %.1f %.1f >50c %.1f%% conf %.3f/%.3f'%(np.median(fv),np.percentile(fv,90),100*(fv>50).mean(),c0[Vq[::2]].mean(),cf[Vq[::2]].mean()),top)
    pickle.dump(out,open('e.pkl','wb'))
