"""Streaks between held notes: energy in the quiet gaps between harmonics, against the source, on steady frames only (dB; 0 = as clean as the source)."""
import numpy as np
def st(x,N=2048,H=512,at=None):
    m=x.mean(1) if x.ndim>1 else x; at=np.arange(N,len(m)-N,H) if at is None else at; w=np.hanning(N); return np.array([np.abs(np.fft.rfft(m[int(a)-N//2:int(a)+N//2]*w))**2 for a in at]),at
def streak(x,y,r,f0=400,f1=5000,SR=44100):
    Y,at=st(y[:int(len(x)/r)-4096]); X,_=st(x,at=np.clip(at*r,2048,len(x)-2048)); b=slice(int(f0/SR*2048),int(f1/SR*2048)); X=X[:,b];Y=Y[:,b]
    from scipy.ndimage import maximum_filter1d
    d=(X[1:]*X[:-1]).sum(1)/np.sqrt((X[1:]**2).sum(1)*(X[:-1]**2).sum(1)+1e-20); sel=np.flatnonzero((d>.93)&(X[1:].sum(1)>X.sum(1).max()*1e-2))+1
    v=X<maximum_filter1d(X,25,axis=1)*10**(-2.2); a=[10*np.log10((Y[i][v[i]].sum()/Y[i].sum()+1e-7)/(X[i][v[i]].sum()/X[i].sum()+1e-7)) for i in sel if v[i].sum()>20]
    if not a: return np.full(3,np.nan)
    return np.array([np.mean(a),np.percentile(a,95),len(a)])
if __name__=='__main__':
    import soundfile as sf
    v,sr=sf.read('/tmp/v2/a.wav')
    from scipy.signal import correlate
    for a,b in((.4,6.2),(12.8,19.)):
        o=v[int(a*sr):int(b*sr)]; e=lambda z:np.convolve(z.mean(1)**2,np.ones(882)/882,'same')[::44]; n0=int((a+5.6)*sr); W=v[n0:n0+len(o)+sr*2]; E=e(o)-e(o).mean(); F=e(W); q=max(range(0,len(F)-len(E)),key=lambda q:E@F[q:q+len(E)]/np.linalg.norm(F[q:q+len(E)]-F[q:q+len(E)].mean())); n=v[n0+q*44:n0+q*44+len(o)]
        print('video passage',a,'shift s',(n0+q*44)/sr-a,'old against new taken as source:',streak(n,o,1.),' reversed:',streak(o,n,1.))
