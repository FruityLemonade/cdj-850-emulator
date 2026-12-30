import numpy as np
def ls(n=63,E=430.,fs=44100,wp=1.,ws=30.):
    """decimate/interpolate by 16: flat to E Hz, silent only where images of 0..E fall (E either side of multiples of 2756.25 Hz)"""
    M=n//2; f=np.arange(0,fs/2,5.); d=abs((f+fs/32)%(fs/16)-fs/32); p=f<=E; s=(~p)&(d<=E); w=np.where(p,wp,np.where(s,ws,1e-3)); A=np.c_[np.ones(len(f)),2*np.cos(2*np.pi*f[:,None]/fs*np.arange(1,M+1))]; h=np.linalg.lstsq(A*w[:,None],p*w,rcond=None)[0]; return np.r_[h[:0:-1],h]
if __name__=='__main__':
    from scipy.signal import firwin
    for nm,h in(('old',firwin(63,1000,fs=44100)),('now',firwin(63,1350,fs=44100,window=('kaiser',6.5))),*[('ls%d'%E,ls(63,E)) for E in(400,430,480)]):
        H=lambda f:20*np.log10(abs(np.exp(-2j*np.pi*np.outer(f,np.arange(len(h)))/44100)@h)+1e-9); print(nm,'pass 100/300/400/450',H(np.array([100,300,400,450])).round(2),'image worst for f<=200/300/400/450',[round(max(H(np.array([k*2756.25+s*f for k in range(1,8) for s in(-1,1) for f in range(20,F+1,20)]))),0) for F in(200,300,400,450)],'worst elsewhere %.0f'%H(np.arange(2300,22000,10.)).max(), 'sum|h| %.2f'%abs(h).sum())
