import sys;sys.path.insert(0,'.')
from common import *
t=sys.argv[1]
from scipy.ndimage import gaussian_filter1d as g
BA={'low':(0,150),'mid':(200,2000),'hi':(5000,14000)}
def onsets(r,b):
    e=env(bp(r,*BA[b]),1.5);L=20*np.log10(e+1e-5);d=L[12:]-L[:-12]
    d[e[12:]<np.percentile(e,97)*.2]=0
    p,_=S.find_peaks(d,height=9,distance=100);return p+6,e
for c,s in CD.items():
  r0,_=load(t,c,'A')
  O={b:onsets(r0,b) for b in BA}
  for v in ['A','B','C','D','E','PV','OLA']:
    r,y=load(t,c,v);row=[]
    for b in BA:
        ps,er=O[b];ey=env(bp(y,*BA[b]),1.5);D=[];att=[];pre=[];pk=[];sh=[]
        for p in ps:
            q=p/s
            if p<200 or p>len(er)-300 or q<200 or q>len(ey)-300: continue
            q=int(round(q)); a=er[p-60:p+100];z=ey[q-120:q+160+0]
            # locate best lag by normalised corr of attack
            m=[np.dot(a,z[k:k+160])/np.linalg.norm(a)/np.linalg.norm(z[k:k+160]) for k in range(0,121)]
            k=int(np.argmax(m));D.append(k-60);z=z[k:k+160]
            sh.append(np.sqrt(np.mean((a/np.linalg.norm(a)-z/np.linalg.norm(z))**2)*160))
            gr=lambda u:np.max(u[8:]-u[:-8])/u.max()
            att.append(20*np.log10(gr(z)/gr(a)));pk.append(20*np.log10(z.max()/a.max()))
            pre.append(10*np.log10((z[15:52]**2).mean()/z.max()**2+1e-5)-10*np.log10((a[15:52]**2).mean()/a.max()**2+1e-5))
        D=np.array(D)
        row.append(f'{b}:n{len(D)} jit{np.std(D):4.1f} p95{np.percentile(abs(D-np.median(D)),95):4.0f} med{np.median(D):3.0f} att{np.mean(att):5.1f}/{np.percentile(att,10):5.1f} pre{np.mean(pre):4.1f}/{np.percentile(pre,90):4.1f} pk{np.mean(pk):5.1f}sd{np.std(pk):3.1f} shp{np.mean(sh):.2f}')
    print(t[:4],c,v,' | '.join(row),flush=True)
