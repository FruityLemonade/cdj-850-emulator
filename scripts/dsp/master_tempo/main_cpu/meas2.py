import sys,os; sys.path.insert(0,'/tmp/coder'); sys.path.insert(0,'/tmp/w'); os.chdir('/tmp/slim')
import numpy as np, concurrent.futures as cf
from mets import *
from scipy.ndimage import minimum_filter1d
R={'p6':1.06,'m8':.92,'up':49/55,'down':55/49}; P=['c','ba','be3','al3','gapcj','bass','fl']
BB=((40,120),(120,400),(450,850),(1000,4000),(5000,14000))
def env(m,b):
    s=butter(3,b,'band',fs=SR,output='sos'); v=sosfiltfilt(s,m)**2; w=int(.012*SR) if b[0]>300 else int(.03*SR); c=np.cumsum(np.pad(v,(1,0))); return ((c[w:]-c[:-w])/w)[::44]
def one(a):
    t,r=a; x=load(f'/tmp/w/in_{t}.raw'); at=[int(q[0]) for q in merge(onsets(x))]; X=[env(x.sum(1),b) for b in BB]; o=[]
    for p in P:
        y=load(f'{p}_{t}_{r}.raw'); T,C=timing(x,y,R[r],0,at,90 if p=='ba' else 40); W=T[C>.8]; L=int(np.median(W)*44.1); d=dist(x,y[:len(y)],R[r],L); h=[]
        for b,e in zip(BB,X):
            q=env(y.sum(1),b); lo=minimum_filter1d(e,37); i=np.arange(1500,min(len(q),int(len(e)/R[r]))-1500); j=((i*44-L)*R[r]/44).round().astype(int); ok=e[j]>e.max()*1e-3; h.append((q[i]<lo[j]*.5)[ok].mean()*100)
        z=y.sum(1)
        o.append((*d,(C<.9).mean()*100,W.std(),*h))
    return t,r,o
if __name__=='__main__':
    A={}
    with cf.ProcessPoolExecutor(4) as e:
        for t,r,o in e.map(one,[(t,r) for t in('equazion','energize','stardust','rainbow') for r in R]): A[t,r]=np.array(o)
    print('       err x5 (dB) | hits poorly matched % | timing std ms | % time >3 dB hole at 40-120,120-400,450-850,1-4k,5-14k')
    for g,k in(('all',list(A)),('speed up/key down',[q for q in A if q[1] in('p6','down')]),('slow/key up',[q for q in A if q[1] in('m8','up')])):
        M=np.mean([A[q] for q in k],0); print(g); [print(f'{p:6}',np.round(M[i],2).tolist()) for i,p in enumerate(P)]
    print('slim wins over ba, cases of 16 per column',sum((A[q][0]<A[q][1]).astype(int) for q in A).tolist())
