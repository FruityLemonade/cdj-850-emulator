from lib import *
import pickle
from multiprocessing import Pool
from scipy.ndimage import uniform_filter1d as uf, maximum_filter1d as mx
from scipy.signal import hilbert, decimate
R=pickle.load(open('r.pkl','rb'))
FC=[250,400,630,1000,1600,2500,4000,6300]
def menv(x):
    out=[]
    for fc in FC:
        b=bp(x,fc/1.15,fc*1.15).sum(1) if 0 else sosfiltfilt(butter(2,[fc/1.15,fc*1.15],'band',fs=SR,output='sos'),x.mean(1))
        e=np.abs(hilbert(b)); e=resample_poly(e,1,40); fs=SR/40
        md=sosfiltfilt(butter(2,[15,150],'band',fs=fs,output='sos'),e)
        W=int(.25*fs); out.append((np.sqrt(uf(md**2,W)),uf(e,W)))
    return np.array(out) # band,2,time at fs/40
def f(a):
    t,m=a; r=ref(t); s=SPD[m]; rr=menv(r); L=len(r)//40; res={}
    fr=None
    for v in 'ABC':
        y=load(t,m,v); yy=menv(y); d=R[t,m][v]; n=yy.shape[2]; c=np.arange(n)*40
        i=np.clip(((c*s+d['med']*44.1)/40).astype(int),0,rr.shape[2]-1)
        q=np.arange(300,n-300,140); q=q[(c[q]*s<len(r)-8000)]
        my=yy[:,0,q]/yy[:,1,q]; mr=rr[:,0,i[q]]/rr[:,1,i[q]]; lv=rr[:,1,i[q]]
        held=(mr<np.percentile(mr,35,axis=1)[:,None])&(lv>np.percentile(lv,40,axis=1)[:,None])
        exc=20*np.log10(my/mr)
        # noise floor: ref shifted? just report excess
        bandexc=np.where(held,exc,np.nan)
        # long-term spectrum by octave-ish at top
        def lts(x): 
            X=np.abs(np.lib.stride_tricks.sliding_window_view(x.mean(1),4096)[::4096]*np.hanning(4096)); 
            return (np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x.mean(1),4096)[::2048]*np.hanning(4096)))**2).mean(0)
        P=lts(y);Q=lts(r[:int(len(y)*s)]); fq=np.arange(2049)*SR/4096
        top=[10*np.log10(P[(fq>=a)&(fq<b)].sum()/Q[(fq>=a)&(fq<b)].sum()) for a,b in ((30,60),(60,150),(150,1000),(1000,5000),(5000,10000),(10000,14000),(14000,17000))]
        # in-segment gain & side ratio
        sd=lambda x:10*np.log10(((x[:,0]-x[:,1])**2).mean()/((x**2).mean()))
        # fine click: 2nd difference peak rel to ref within +-20ms
        cy=np.abs(np.diff(y,3,axis=0)).max(1); cr=np.abs(np.diff(r,3,axis=0)).max(1)
        cy=mx(cy,45)[::44]; cr=mx(cr,45+1760)[::44]; j=np.clip(((np.arange(len(cy))*44*s+d['med']*44.1)/44).astype(int),0,len(cr)-1)
        cl=20*np.log10((cy+1e-3)/(cr[j]+1e-3))
        res[v]=(c[q]/SR,bandexc,top,sd(y)-sd(r),(cl>3).mean()*100,cl.max(),np.argmax(cl)*44/SR)
    return t,m,res
if __name__=='__main__':
    with Pool(4) as p: Z={(t,m):x for t,m,x in p.imap(f,[(t,m) for t in TR for m in MO],1)}
    pickle.dump(Z,open('z.pkl','wb'))
    for k,x in Z.items():
        print(k)
        for v in 'ABC':
            q,b,top,sd,cl,cm,ct=x[v]
            w=np.nanmean(b,0)
            print(' ',v,'rough excess mean %.2f p95 %.2f %%>3dB %.1f'%(np.nanmean(b),np.nanpercentile(b,95),100*(b[~np.isnan(b)]>3).mean()),'worst t %.1f (%.1f)'%(q[np.nanargmax(w)],np.nanmax(w)),'LTS',np.round(top,2),'side %.2f'%sd,'click %.3f max %.1f @%.1f'%(cl,cm,ct))
    r=ref(TR[3]); e=lambda x:10*np.log10((x**2).sum(1)[:41*SR].reshape(41,-1).mean(1)+1e-9).round().astype(int)
    print('Rainbow bass',e(bp(r,30,150)));print('mid',e(bp(r,300,3000)));print('hi',e(bp(r,5000,None)))
