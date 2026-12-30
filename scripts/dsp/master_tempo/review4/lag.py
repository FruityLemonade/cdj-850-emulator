from common import *; import sys
from concurrent.futures import ProcessPoolExecutor
W=[.12,.06,.03,.025,.025]
def track(y,x,s,w,hop=.02,R=.075):
    n=int(w*SR);r=int(R*SR);cs=np.concatenate([[0],np.cumsum(x*x)]);ts=np.arange(.2,len(y)/SR-.2,hop);L=[];C=[];E=[]
    for t in ts:
        a=int(t*SR)-n//2;g=y[a:a+n];c=int(t*s*SR)-n//2
        lo=c-r
        if lo<0 or c+r+n>len(x): L.append(np.nan);C.append(np.nan);E.append(0);continue
        seg=x[lo:c+r+n];N=len(seg)+n
        N=2**int(np.ceil(np.log2(N)));cc=np.fft.irfft(np.fft.rfft(seg,N)*np.conj(np.fft.rfft(g,N)),N)[:2*r+1]
        e=cs[lo+n:lo+n+2*r+1]-cs[lo:lo+2*r+1];nc=cc/np.sqrt(e*(g@g)+1e-9)
        k=nc.argmax();L.append((k-r)/SR*1000);C.append(nc[k]);E.append(g@g/n)
    return ts,np.array(L),np.array(C),np.array(E)
def job(a):
    t,m=a;x=ref(t).mean(1);xb=[bp(x,*b) for b in B];res={}
    for v in 'ABCDE':
        y=out(t,m,v).mean(1)
        for i,b in enumerate(B): res[f'{v}{i}']=np.array(track(bp(y,*b),xb[i],SP[m],W[i]))
    np.savez(f'lag_{t}_{m}.npz',**res)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p: list(p.map(job,[(t,m) for t in T for m in M]))
