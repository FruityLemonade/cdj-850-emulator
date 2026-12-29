import numpy as np
from numba import njit
from scipy.signal import butter,sosfilt,sosfiltfilt
SR=44100
def load(f): return np.fromfile(f,'<i2').reshape(-1,2)/32768
def onsets(x,both=False):
    """causal-ish attack detector (needs ~10 ms look-ahead): energy rise in low and high band, 1.45 ms steps"""
    H=64; m=x.sum(1)/2; res=[]
    for lohi,fc in(('low',160),('high',2500)):
        b=sosfilt(butter(2,fc,lohi,fs=SR,output='sos'),m); n=len(b)//H
        W=6 if lohi=='low' else 3
        e=(b[:n*H].reshape(n,H)**2).mean(1); c=np.cumsum(np.pad(e,(1,0)))
        idx=np.arange(n); post=(c[np.minimum(idx+W,n)]-c[idx])/W; pre=(c[idx]-c[np.maximum(idx-16,0)])/16
        pkr=np.zeros(n); g=0
        for i in range(n): g=max(post[i],g*.9985); pkr[i]=g
        nov=10*np.log10((post+1e-7)/(pre+1e-7)); nov[post<pkr*(.1 if lohi=='low' else .15)]=0
        th=6 if lohi=='low' else 6
        i=1
        while i<n-W-1:
            if nov[i]>th and nov[i]>=nov[max(0,i-3):i+5].max():
                res.append((i*H,nov[i],lohi)); i+=40
            else: i+=1
    res.sort(); return res
def merge(on,gap=.03):
    o=[]
    for t,n,b in on:
        if o and t-o[-1][0]<gap*SR:
            if b=='low' or n>o[-1][1]: o[-1]=(o[-1][0],max(n,o[-1][1]),b)
        else: o.append((t,n,b))
    return o
if __name__=='__main__':
    for n in('equazion','energize','stardust'):
        x=load(f'in_{n}.raw'); o=onsets(x); lo=[t/SR for t,_,b in o if b=='low']; hi=[t/SR for t,_,b in o if b=='high']
        print(n,'low',len(lo),np.round(np.diff(lo)[-30:],3),'high',len(hi))
