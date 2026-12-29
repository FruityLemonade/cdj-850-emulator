import sys;sys.path.insert(0,'.')
from common import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
def panel(fn,t,c,T0,wid,lo,hi,envl=0):
    s=CD[c];V=['ref','A','B','C','D','E'];fig,ax=plt.subplots(6,len(T0),figsize=(5*len(T0),11),squeeze=False)
    for v in V:
        r,y=load(t,c,'A' if v=='ref' else v);x=r if v=='ref' else y;x=bp(x.mean(1),lo,hi)
        for j,T in enumerate(T0):
            q=T/CD[c] if 0 else T
            a=int((T*s if v=='ref' else T)*SR);w=int(wid*SR);z=x[max(a-w,0):a+w];tt=(np.arange(len(z))-w)/SR*1000/(s if v=='ref' else 1)
            ax[V.index(v)][j].plot(tt,z,lw=.6);ax[V.index(v)][j].set_title(f'{v} {T}',fontsize=8);ax[V.index(v)][j].grid(alpha=.3)
    for j in range(len(T0)):
        m=max(abs(np.array(a.get_ylim())).max() for a in ax[:,j]);[a.set_ylim(-m,m) for a in ax[:,j]]
    plt.tight_layout();plt.savefig(fn,dpi=55);plt.close()
# T in pitch-normalised output seconds
panel('dbl1.png','Energize','key_up2',[2.27,8.89,9.65],.09,300,14000)
panel('dbl2.png','Energize','tempo-8%',[9.99,22.75,24.21],.09,300,14000)
