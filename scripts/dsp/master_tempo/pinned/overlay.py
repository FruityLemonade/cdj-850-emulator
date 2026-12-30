"""Every hit at -16 % on top of each other around its ideal place: stock, slim, pinned. Real tracks, picture only."""
from ev import *; from lock import detect; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, sys
SRC=dict(equazion='Equazion 4',energize='Energize')
def med_lag(x,y,b):
    X,Y=env(x,b),env(y,b); k=np.arange(1500,int(len(X)/.84)-1500); k=k[k<len(Y)-500]; W=X[(k*.84).astype(int)]; W=W-W.mean(); q=max(range(-60,61),key=lambda q:np.dot(W,Y[np.clip(k+q,0,len(Y)-1)])); return q
def run(t):
    G=10**(-6/20); x=load(f'/tmp/w/in_{t}.raw')[44100:44100*18]*G; fig,ax=plt.subplots(2,3,figsize=(12,6),sharex=True,sharey=True,facecolor='#fcfcfb')
    for c,(n,nm) in enumerate((('stock','Stock Master Tempo'),('slim','Slim'),('new','New: pinned'))):
        f=f'/tmp/x/r9_{t}_tempo-16%_new.npy' if n=='new' else f'/tmp/x/r8_{t}_tempo-16%_{n}.npy'; y=np.load(f).astype(float)
        for r,(b,l) in enumerate((((6000,14000),'Hi-hats'),((40,120),'Kicks'))):
            lag=med_lag(x,y,b)/2; e=hits(x,y,.84,b,lag=lag,ret=True); N,M,p,sd,_,_=hits(x,y,.84,b,lag=lag); a=ax[r,c]; e=e[:40]; T=(np.arange(e.shape[1])-50)/2
            for q in e: a.plot(T,q/max(q.max(),1e-9),color='#2a78d6',lw=1,alpha=.35)
            a.axvline(0,color='#898781',lw=1); a.set_xlim(-20,30); a.set_ylim(0,1.05); a.set_facecolor('#fcfcfb'); a.set_yticks([]); a.grid(axis='x',color='#e1e0d9',lw=.6); a.set_axisbelow(True)
            for s in a.spines.values(): s.set_visible(False)
            a.set_title((nm+'\n' if r==0 else '')+f'{l}: 9 in 10 within ±{p:.1f} ms',fontsize=11,color='#0b0b0b',loc='left'); print(t,n,l,N,round(p,2),len(e))
            if r: a.set_xlabel('ms from the ideal place',color='#52514e',fontsize=10)
            a.tick_params(colors='#52514e',labelsize=9,length=0)
    fig.suptitle(f'{SRC[t]} at -16 %: up to 40 hits laid on top of each other',x=.01,ha='left',fontsize=14,color='#0b0b0b'); fig.tight_layout(); fig.savefig(f'/tmp/x/overlay_{t}.png',dpi=150)
for t in SRC: run(t)
