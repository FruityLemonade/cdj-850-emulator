from c import *
import sys,json
# local timing + multi-res log-spec distances
def env(x,cent,n):
    A=abs(stft_at(x,cent,n));return A
m=ref.mean(1)
h=.005
edges=np.geomspace(120,12000,33)
def bands(A,n):
    f=np.fft.rfftfreq(n,1/sr);return np.array([10*np.log10((A[:,(f>=a)&(f<b)]**2).sum(1)+1e-11) for a,b in zip(edges,edges[1:]) if ((f>=a)&(f<b)).any()]).T
out={}
t=np.arange(.3,39.3,h)
R=bands(env(m,t*sr,1024),1024)
def run(x,sp):
    # output sampled on source time grid
    X=bands(env(x,t/sp*sr,1024),1024)
    L=12;res=[]
    # flux-type features for timing
    k=np.hanning(5);k/=k.sum()
    dR=np.gradient(S.convolve(R,k[:,None],'same'),axis=0);dX=np.gradient(S.convolve(X,k[:,None],'same'),axis=0)
    w=200;off=[]
    for i in range(L,len(t)-w-L,100):
        cc=[(dR[i:i+w]*dX[i+l:i+l+w]).sum() for l in range(-L,L+1)];j=int(np.argmax(cc));d=0
        if 0<j<2*L: a,b,c=cc[j-1:j+2];d=.5*(a-c)/(a-2*b+c)
        off.append((j+d-L)*h*1000)
    return np.array(off)
if __name__=='__main__':
    for c in CASES:
        for l in 'ABCDE':
            x=load(c,l).mean(1);o=run(x,SP[c]);med=np.median(o)
            print(c,l,'offset(src ms) med %.1f sd %.1f p5..p95 %.1f..%.1f slope %.2f'%(med,o.std(),*np.percentile(o,[5,95]),np.polyfit(np.arange(len(o))*.5,o,1)[0]),'len err ms %.1f'%((len(x)/sr*SP[c]-(41 if 'tempo' in c else 40))*1000))
            out[c+l]=med
    json.dump(out,open('off.json','w'))
