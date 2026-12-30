from c import *
from concurrent.futures import ProcessPoolExecutor
import pickle
BANDS=[(40,180),(300,1500),(2500,7000)]
hop=.01
def lagtrack(x,sp,lo,hi,win):
    b=S.butter(4,[lo,hi],'bp',fs=sr,output='sos');dec=1 if hi>3000 else 4
    r=S.sosfiltfilt(b,ref.mean(1))[::dec];y=S.sosfiltfilt(b,x)[::dec];fs=sr/dec
    n=int(win*fs)//2*2;M=int(.05*fs);T=np.arange(.3,39.2,hop*sp)
    lag=[];cc=[]
    for s in T:
        o=int(s/sp*fs);c=int(s*fs)
        a=y[o-n//2:o+n//2]
        if c-n//2-M<0 or c+n//2+M>len(r) or len(a)<n: lag.append(np.nan);cc.append(np.nan);continue
        z=r[c-n//2-M:c+n//2+M]
        k=S.fftconvolve(z,a[::-1],'valid');cs=np.cumsum(np.r_[0,z**2]);e=cs[n:]-cs[:-n]
        q=k/np.sqrt(e*(a**2).sum()+1e-20);j=int(q.argmax())
        lag.append((c+j-M)/fs-o/fs);cc.append(q[j])
    return T,np.array(lag),np.array(cc)
def job(a):
    c,l=a;x=load(c,l).mean(1);return a,[lagtrack(x,SP[c],lo,hi,w) for (lo,hi),w in zip(BANDS,(.05,.025,.012))]
if __name__=='__main__':
    with ProcessPoolExecutor(3) as e:G=dict(e.map(job,[(c,l) for c in CASES for l in 'ABCDE']))
    pickle.dump(G,open('g.pkl','wb'))
    for k,v in G.items():
        s='%-9s %s '%k
        for T,L,C in v:
            d=np.diff(L);j=np.where(abs(d)>.0008)[0]
            j=j[np.r_[True,np.diff(j)>2]] if len(j) else j
            dev=(L+0-T*(1-1/SP[k[0]]))*1000
            s+='| cc %.3f p5 %.2f <.8:%.0f%% jumps/s %.1f med|jump| %.1fms dev range %.0f..%.0f '%(np.nanmean(C),np.nanpercentile(C,5),100*np.nanmean(C<.8),len(j)/len(T)/hop,np.median(abs(d[j]))*1000 if len(j) else 0,*np.nanpercentile(dev,[2,98]))
        print(s)
