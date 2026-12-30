from c import *;import sys,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p
import pickle
R=pickle.load(open('r.pkl','rb'))[4]
c,a,b,fmax,n=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5])
f,ax=p.subplots(3,2,figsize=(20,20));tt=np.linspace(a,b,500);ff=np.fft.rfftfreq(n,1/sr);k=ff<fmax
for q,l in zip(ax.flat,['ref']+list('ABCDE')):
    if l=='ref':x=ref.mean(1);pos=tt*sr
    else:x=load(c,l).mean(1);pos=(tt+np.polyval(R[c,l]['map'],tt))/SP[c]*sr
    A=20*np.log10(abs(stft_at(x,pos,n))+1e-6)[:,k]
    q.imshow(A.T,origin='lower',aspect='auto',extent=(a,b,0,fmax),vmin=-95,vmax=-35,cmap='magma');q.set_title(c+' '+l)
p.tight_layout();p.savefig(sys.argv[6],dpi=60)
