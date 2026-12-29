import sys;sys.path.insert(0,'.')
from common import *
# loudest low hits: peak level (<150Hz waveform peak), attack level in mids, crest of 20ms frames in 300-8k ("edge"), stereo corr
for t in TR:
 for c,s in CD.items():
  o=[]
  for v in 'ref A B C D E OLA'.split():
    r,y=load(t,c,'A' if v=='ref' else v);x=r if v=='ref' else y
    def pk(z,w):
        z=abs(z);n=len(z)//w;return z[:n*w].reshape(n,w).max(1)
    m=x.mean(1);b=bp(m,300,8000);w=int(882);P=pk(b,w);n=len(P);R=np.sqrt((b[:n*w].reshape(n,w)**2).mean(1));g=R>np.percentile(R,40)
    lo=pk(bp(m,30,150),int(SR*.1/(s if v!='ref' else 1)))
    k=np.percentile(lo,90)
    cr=np.median(20*np.log10(P/R)[g])
    base=(cr,k,np.percentile(abs(m),99.9),abs(x).max()) if v=='ref' else base
    o.append(f'{v}: crest{cr-base[0]:+.1f} kick{20*np.log10(k/base[1]):+.1f} pk999{20*np.log10(np.percentile(abs(m),99.9)/base[2]):+.1f} pk{20*np.log10(abs(x).max()/base[3]):+.1f}')
  print(t[:4],c,' | '.join(o[1:]))
