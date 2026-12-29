import numpy as np
SR=44100
def wsola(x,rate,lo_ms,hi_ms,fade_ms,corr_ms=None,thresh_ms=None,dec=4,transient=True):
    """Splice stretch as the DSP does it (play 1:1, jump when the drift is large), but the jump
    length is the one whose waveform matches best. rate>1 skips, rate<1 repeats."""
    n=int(len(x)/rate)-SR//4; out=np.zeros((n,2)); m=x.sum(1)
    k=np.ones(dec*2+1)/(dec*2+1); md=np.convolve(m,k,'same')
    lo,hi,fd=[int(v*SR/1000) for v in (lo_ms,hi_ms,fade_ms)]
    cl=int((corr_ms or fade_ms)*SR/1000)
    p=0; o=0; jumps=[]; fast=rate>1
    w=(.5-.5*np.cos(np.pi*(np.arange(fd)+.5)/fd))[:,None]
    e=np.convolve(np.abs(np.diff(m,prepend=0)),np.ones(64)/64,'same')
    while o<n:
        step=64
        drift=o*rate-p              # how far the nominal position is ahead
        go=(drift>=lo) if fast else (-drift>=lo)
        if go and p-hi>0 and p+hi+fd+cl+64<len(x):
            sgn=1 if fast else -1
            lmax=int(min(hi,max(lo+8,abs(drift)*1.0+ (hi-lo))))
            lags=np.arange(lo,lmax,dec)
            a=md[p:p+cl:dec]; c=np.array([np.dot(a,md[p+sgn*L:p+sgn*L+cl:dec])/np.sqrt(1e-9+np.dot(md[p+sgn*L:p+sgn*L+cl:dec],md[p+sgn*L:p+sgn*L+cl:dec])*np.dot(a,a)) for L in lags])
            b=int(np.argmax(c)); L=int(lags[b])
            # refine to a sample
            f=range(max(lo,L-dec),L+dec+1); a=m[p:p+cl]
            L=max(f,key=lambda q:np.dot(a,m[p+sgn*q:p+sgn*q+cl])/np.sqrt(1e-9+np.dot(m[p+sgn*q:p+sgn*q+cl],m[p+sgn*q:p+sgn*q+cl])))
            hit=transient and max(e[p:p+fd].max(),e[p+sgn*L:p+sgn*L+fd].max())>2.5*np.median(e[max(0,p-4000):p+4000])
            urgent=abs(drift)>hi
            if (c[b]>.9 and not hit) or urgent:
                q=p+sgn*L; g=min(fd,n-o)
                out[o:o+g]=x[p:p+g]*(1-w[:g])+x[q:q+g]*w[:g]; jumps.append((o,sgn*L,float(c[b]))); p=q+g;o+=g; continue
        g=min(step,n-o); out[o:o+g]=x[p:p+g]; p+=g;o+=g
    return out,jumps
def pv(x,rate,N=4096,ov=4,reset=True):
    """Phase vocoder, identity phase locking, stereo locked to the mid signal, phase reset at onsets."""
    H=N//ov; w=np.hanning(N+1)[:-1]; n=int(len(x)/rate)-SR//4; out=np.zeros((n+N,2)); norm=np.zeros(n+N)
    om=2*np.pi*np.arange(N//2+1)*H/N; ph=None; x=np.pad(x,((N//2,N),(0,0))); prevflux=0; hist=[]
    for i in range(n//H):
        t=int(round(i*H*rate)); 
        if t<H: s=t
        A=np.fft.rfft(x[t:t+N]*w[:,None],axis=0); M=A.sum(1); mag=np.abs(M); an=np.angle(M)
        if t>=H: B=np.fft.rfft((x[t-H:t-H+N]*w[:,None]).sum(1))
        else: B=M
        d=an-np.angle(B)-om; d-=2*np.pi*np.round(d/2/np.pi); inc=om+d
        if reset:
            pm=np.abs(B); hf=slice(N//40,None); flux=np.maximum(mag[hf]-pm[hf],0).sum()/(pm[hf].sum()+1e-6)
            onset=flux>.6 and prevflux<=.6; prevflux=flux
        else: onset=False
        if ph is None or t<H: new=an.copy()
        else:
            pk=np.flatnonzero((mag[2:-2]>mag[1:-3])&(mag[2:-2]>=mag[3:-1])&(mag[2:-2]>mag[:-4])&(mag[2:-2]>=mag[4:]))+2
            if len(pk)==0: pk=np.array([1])
            ed=np.searchsorted((pk[:-1]+pk[1:])/2,np.arange(len(mag))); own=pk[ed]
            rot=ph[own]+inc[own]-an[own]
            new=an+rot
            if onset: k=N//220; new[k:]=an[k:]
        y=np.fft.irfft(A*np.exp(1j*(new-an))[:,None],axis=0)*w[:,None]
        ph=new; o=i*H; g=min(N,n+N-o); out[o:o+g]+=y[:g]; norm[o:o+g]+=w[:g]**2
    return (out/np.maximum(norm,.1)[:,None])[N//2:n]
