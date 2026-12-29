"""synthetic tests with known answers"""
import sys; from algs import pv2; from new import *; from algs import wsola2; from scipy.signal import hilbert,sosfiltfilt; warm()
from heal import *
S4=6*SR; t=np.arange(S4)/SR
def tone(fs,h=((1,1.),)): return sum(a*np.sin(2*np.pi*f*k*t+.7*f) for f in fs for k,a in h)
def kick():
    y=np.zeros(S4)
    for i in range(0,12):
        a=int((.1+.5*i)*SR); u=np.arange(min(int(.3*SR),S4-a))/SR; y[a:a+len(u)]+=np.exp(-u/.09)*np.sin(2*np.pi*(48*u+4*(1-np.exp(-u/.02))))+ .3*np.exp(-u/.003)*np.random.default_rng(3).standard_normal(len(u))
    return y
harm=((1,1.),(2,.5),(3,.3),(4,.2))
X={'sub41':tone([41.2]),'bass55h':tone([55],harm),'bass73h':tone([73.4],harm),'min9 chord':tone([110,130.8,164.8,196,246.9],((1,1.),(2,.3))),'pad+sub':tone([43.65])+.4*tone([174.6,207.7,261.6,311.1],((1,1.),(2,.4),(3,.2))),'gliss':np.sin(2*np.pi*np.cumsum(45+30*t/6)/SR),
'kick+bass55':.9*kick()+.5*tone([55],harm),'kick+chord':.9*kick()+.12*tone([220,261.6,329.6,392],harm)}
X={k:.4*v/abs(v).max() for k,v in X.items()}
def dirt(x,y,r):
    # residual energy (dB) outside +-3 Hz-ish of the partials, long window: 1 s frames
    n=SR; w=np.blackman(n); q=[]
    for z in(x,y):
        P=0
        for a in range(SR,len(z)-n,SR//2): P=P+abs(np.fft.rfft(z[a:a+n]*w))**2
        q.append(P/P.sum())
    A,B=q; from scipy.ndimage import maximum_filter1d as mf
    mask=mf(A,7)<1e-5*A.max(); return 10*np.log10(B[mask].sum()/B[~mask].sum()+1e-9)
def envdev(x,y,lo,hi):
    s=butter(3,[lo,hi],'band',fs=SR,output='sos'); e=abs(hilbert(sosfiltfilt(s,y)))[SR:-SR]; return 20*np.log10(np.percentile(e,1)/np.median(e))
if __name__=='__main__':
    V=sys.argv[1].split(','); print('%-14s%5s  '%('dirt dB|bass dip','')+' '.join('%14s'%v for v in V))
    import collections; av=collections.defaultdict(list)
    for nm,z in X.items():
        x=np.stack([z,z],1)
        for r in(1.06,.92,49/55,55/49):
            o=[]
            for v in V:
                y=wsola2(x,r,wp=10)[0] if v=='C' else pv2(x,r,split_reset=True)[0] if v=='D' else VAR[v](x,r)
                y=y[:,0]; y=y[:len(y)-SR//4]
                if 'kick' in nm: a,b=dirt(z,y,r),0.
                else: a,b=dirt(z,y,r),envdev(z,y,35,120) if 'chord' not in nm else envdev(z,y,105,350)
                o.append('%7.1f %6.1f'%(a,b)); av[v].append((a,b))
            print('%-14s%5.2f  '%(nm,r)+' '.join(o))
    print('%-21s'%'mean'+' '.join('%7.1f %6.1f'%tuple(np.mean(av[v],0)) for v in V))
