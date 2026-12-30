import numpy as np; from formant import *
from scipy.signal import lfilter
V={'a':(730,1090,2440,3400),'i':(270,2290,3010,3600),'u':(300,870,2240,3300),'e':(530,1840,2480,3500),'o':(570,840,2410,3300)}; BW=(80,100,140,200)
def synth(f0,fm,n=SR*2):
    t=np.arange(n)/SR; vib=1+.01*np.sin(2*np.pi*5.2*t); ph=np.cumsum(f0*vib)/SR; x=np.zeros(n)
    for h in range(1,int(9000/f0)): x+=np.cos(2*np.pi*h*ph)/h
    for F,B in zip(fm,BW): p=np.exp(-np.pi*B/SR); x=lfilter([1-2*p*np.cos(2*np.pi*F/SR)+p*p],[1,-2*p*np.cos(2*np.pi*F/SR),p*p],x)
    return x/abs(x).max()*.3
def harm(x,f0):
    """level of every harmonic up to 6 kHz"""
    w=np.hanning(len(x)-SR); P=abs(np.fft.rfft(x[SR//2:-SR//2]*w)); f=np.arange(len(P))*SR/len(w); return np.array([20*np.log10(np.sqrt((P[(f>h*f0*.97-3)&(f<h*f0*1.03+3)]**2).sum())+1e-9) for h in range(1,int(6000/f0))])
def score(**kw):
    e0=[];e1=[]
    for r in(55/49,49/55):
        for f0 in(120,200,320,480):
            for v,fm in V.items():
                g=synth(f0*r,fm); s=synth(f0*r,[F*r for F in fm]); G,S,Y=harm(g,f0*r),harm(s,f0*r),harm(fix(s,r,**kw)[:,0],f0*r)
                sel=G>G.max()-45; d=lambda Z:np.std((Z-G)[sel]); e0.append(d(S)); e1.append(d(Y))
    e0=np.array(e0).reshape(2,4,5); e1=np.array(e1).reshape(2,4,5); return e0.mean(),e1.mean(),e1.mean((0,2)).round(2),e0.mean((0,2)).round(2)
if __name__=='__main__':
    import concurrent.futures as cf
    C=[dict(q=q,N=N,H=N//4) for N in(1024,2048) for q in(.8,1.2,1.6,2.2)]+[dict(q=1.6,it=0),dict(q=1.6,it=10)]
    with cf.ProcessPoolExecutor(4) as e:
        for c,o in zip(C,e.map(_s:=lambda c:score(**c),C) if 0 else [f.result() for f in [e.submit(score,**c) for c in C]]): print(c,'before %.2f after %.2f dB; by pitch 120/200/320/480'%o[:2],o[2],'before',o[3])
