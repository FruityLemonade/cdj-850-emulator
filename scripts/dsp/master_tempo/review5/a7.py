from lib import *
import pickle
R=pickle.load(open('r.pkl','rb'))
from scipy.ndimage import uniform_filter1d as uf
FT={'tempo+6%':1,'tempo-8%':1,'key_up2':49/55,'key_down2':55/49}
def tops(b,v,z='dip',k=4):
    L=[]
    for (t,m),x in R.items():
        d=x[v]; q=d[b,'loose',z].copy()
        for _ in range(3):
            i=int(np.argmax(q)); L.append((float(q[i]),t,m,round(d['t'][i]*FT[m],2),d['t'][i])); q[abs(d['t']-d['t'][i])<.5]=0
    L.sort(reverse=True); return L[:k]
for v in 'ABC':
  for b in ('bass','mid','high'):
    print(v,b,'dips(loose)',[(round(a,1),t[:4],m,ft) for a,t,m,ft,_ in tops(b,v)],'n>2dB',sum(((x[v][b,'loose','dip'][1:]>2)&(x[v][b,'loose','dip'][:-1]<=2)).sum() for x in R.values()),'n>1',sum(((x[v][b,'loose','dip'][1:]>1)&(x[v][b,'loose','dip'][:-1]<=1)).sum() for x in R.values()),
     'bumps',[(round(a,1),t[:4],m,ft) for a,t,m,ft,_ in tops(b,v,'bump',2)])
  L=[]
  for (t,m),x in R.items():
    for a in x[v]['att']: L.append((a[4],t[:4],m,round(a[1]*FT[m],2),round(a[3],2)))
  L.sort(); print(v,'att',[(round(a[0],1),)+a[1:] for a in L[:8]])
def show(t,m,v,c0,span=.05,step=.005):
    y=load(t,m,v); r=ref(t); d=R[t,m][v]; c=np.arange(c0-span,c0+span,step)
    o=np.load(f'tr_{t[:3]}_{m}_{v}_mid.npy'); lg=np.interp(c*SR,o[:,0],o[:,1])
    print(t,m,v,'undone t',round(c0,2),'file t',round(c0*FT[m],2))
    for b,(lo,hi,W) in {'bass':(30,150,1323),'mid':(300,2000,441),'high':(3000,16000,264)}.items():
        e=lambda x:10*np.log10(uf((bp(x[max(0,0):],lo,hi)**2).sum(1),W)+1e-9)
        ey,er=e(y),e(r)
        print(b,'y',ey[(c*SR).astype(int)].round(0).astype(int),'\n     r',er[(c*SR*SPD[m]+d['med']*44.1).astype(int)].round(0).astype(int))
    print('lag',(lg/44.1).round(1))
show('Energize','key_up2','C',20.68); show('Energize','key_up2','C',8.35); show('Stardust','key_up2','B',30.30); show('Energize','key_down2','B',32.62)
# lost attacks per track
for (t,m),x in R.items(): print(t[:4],m,' '.join(f'{v}: lost {(x[v]["att"][:,3]<.7).sum()} weak>2dB {(x[v]["att"][:,4]<-2).sum()} of {len(x[v]["att"])}' for v in 'ABC'))
