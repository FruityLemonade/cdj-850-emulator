from c import *
from b import run
import sys,pickle
from concurrent.futures import ProcessPoolExecutor
h=.005;t=np.arange(.3,39.2,h);m=ref.mean(1)
V=np.zeros(len(t),bool)
for a,b in [(.4,7.2),(8.7,13.5),(14.3,21.4),(22.9,27.9)]: V|=(t>a)&(t<b)
PAD=((t>7.5)&(t<8.5))|((t>13.7)&(t<14.2))|((t>21.7)&(t<22.8)); PER=t>29.5
def hp(d,sec):
    k=int(sec/h)|1;w=np.ones(k)/k
    n=S.fftconvolve(np.ones_like(d),w[:,None],'same',axes=0)
    return d-S.fftconvolve(d,w[:,None],'same',axes=0)/n
def inst(x,cent,n):
    A=stft_at(x,cent,n);B=stft_at(x,cent+16,n)
    k=np.arange(n//2+1)*2*np.pi/n
    dp=np.angle(B*np.conj(A)*np.exp(-1j*k*16))
    return A,(k+dp/16)*sr/2/np.pi
def pulse(x,cent,lo=1500,hi=4500):
    b=S.butter(4,[lo,hi],'bp',fs=sr,output='sos');e=abs(S.hilbert(S.sosfiltfilt(b,x)))
    E=abs(stft_at(e,cent,2048)); f=np.fft.rfftfreq(2048,1/sr)
    # glottal-rate modulation (200-900Hz) / dc ; roughness 30-150
    sel=(f>200)&(f<900)
    return 2*E[:,sel].max(1)/E[:,0],np.sqrt((E[:,(f>=40)&(f<=150)]**2).sum(1))*2/E[:,0]
def analyse(x,sp,shift=None):
    if shift is None:
        o=run(x.mean(1),sp)/1000;tt=.3+np.arange(len(o))*.5+.5
        p=np.polyfit(tt,o,1)
        for _ in range(3):
            r=o-np.polyval(p,tt);g=abs(r)<np.median(abs(r))*3+1e-4;p=np.polyfit(tt[g],o[g],1)
    else:p=shift
    c=(t+np.polyval(p,t))/sp*sr;cr=t*sr;xm=x.mean(1);r={}
    r['map']=p
    for n in (512,2048,8192):
        A=20*np.log10(abs(stft_at(m,cr[::2],n))+1e-6);B=20*np.log10(abs(stft_at(xm,c[::2],n))+1e-6)
        f=np.fft.rfftfreq(n,1/sr);s=(f>150)&(f<8000);A=A[:,s];B=B[:,s]
        w=np.clip(A-A.max(1)[:,None]+50,0,50);w/=w.sum(1)[:,None]
        r['lsd%d'%n]=(w*abs(A-B)).sum(1)
    n=4096;f=np.fft.rfftfreq(n,1/sr)
    A,FA=inst(m,cr,n);B,FB=inst(xm,c,n)
    a=20*np.log10(abs(A)+1e-7);b=20*np.log10(abs(B)+1e-7)
    s=(f>700)&(f<4000);pk=(a==maximum_filter1d(a,9,axis=1))&s&(a>a[:,s].max(1)[:,None]-30)
    vl=(-a==maximum_filter1d(-a,9,axis=1))&s
    cnt=pk.sum(1)
    cents=1200*np.log2(np.maximum(FB,20)/np.maximum(FA,20))
    ce=np.where(pk,np.clip(cents,-100,100),0)
    r['cents_abs']=abs(ce).sum(1)/cnt; r['cents_med']=np.array([np.median(cents[i][pk[i]]) for i in range(len(t))])
    d=b-a
    pd=(d*pk).sum(1)/cnt; r['valley']=(d*vl).sum(1)/vl.sum(1)-pd
    D=hp(d,.4);r['warble']=np.sqrt((D**2*pk).sum(1)/cnt)
    s2=(f>120)&(f<900);pk2=(a==maximum_filter1d(a,9,axis=1))&s2&(a>a[:,s2].max(1)[:,None]-25)
    r['warbleLow']=np.sqrt((D**2*pk2).sum(1)/pk2.sum(1))
    pr,ro=pulse(m,cr);px,rx=pulse(xm,c);r['pulse_ref']=pr;r['pulse']=px;r['rough']=rx;r['rough_ref']=ro
    # bass 30-120
    e=[]
    for y,cc in((m,cr),(xm,c)):
        bb=S.butter(4,[35,140],'bp',fs=sr,output='sos');z=abs(S.hilbert(S.sosfiltfilt(bb,y)));e.append(20*np.log10(np.interp(cc,np.arange(len(z)),z)+1e-5))
    r['bassdev']=abs(hp((e[1]-e[0])[:,None],.6)[:,0])
    # side/mid HF by frame
    lv=[]
    for y,cc in((ref,cr),(x,c)):
        M=abs(stft_at(y.mean(1),cc[::2],2048));Z=abs(stft_at((y[:,0]-y[:,1])/2,cc[::2],2048));ff=np.fft.rfftfreq(2048,1/sr);q=(ff>300)&(ff<8000)
        lv.append(10*np.log10((Z[:,q]**2).sum(1)/(M[:,q]**2).sum(1)))
    r['stereo']=lv[1]-lv[0]
    # HF onset rise
    bb=S.butter(4,[3000,14000],'bp',fs=sr,output='sos');q=[]
    for y,cc in((m,cr),(xm,c)):
        z=S.sosfiltfilt(bb,y)**2;z=S.fftconvolve(z,np.hanning(176)/88,'same');q.append(10*np.log10(np.interp(cc,np.arange(len(z)),z)+1e-9))
    r['hf_ref'],r['hf']=q
    return r
def job(a):
    c,l=a
    if c=='ctl':
        x=ref.copy();n=np.arange(len(x))/sr
        if l=='warb': # 5Hz +-6 cents
            pos=np.arange(len(x))+sr*(6/1200*np.log(2))/(2*np.pi*5)*np.sin(2*np.pi*5*n);x=np.stack([np.interp(pos,np.arange(len(x)),x[:,i]) for i in(0,1)],1)
        if l=='comb': x[441:]+=.5*ref[:-441]
        if l=='noise': x+= .003*np.random.default_rng(0).normal(size=x.shape)
        if l=='allp':
            rng=np.random.default_rng(1);H=np.exp(1j*rng.uniform(-np.pi,np.pi,1025));X=S.stft(x.T,sr,nperseg=2048,noverlap=1536)[2]*H[None,:,None];x=S.istft(X,sr,nperseg=2048,noverlap=1536)[1].T[:len(ref)]
        return a,analyse(x,1.,(0,0))
    return a,analyse(load(c,l),SP[c])
if __name__=='__main__':
    jobs=[('ctl',k) for k in('same','warb','comb','noise','allp')]+[(c,l) for c in CASES for l in 'ABCDE']
    with ProcessPoolExecutor(3) as e:R=dict(e.map(job,jobs))
    pickle.dump((t,V,PAD,PER,R),open('r.pkl','wb'))
