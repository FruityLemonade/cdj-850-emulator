from lib import *
import pickle
R=pickle.load(open('r.pkl','rb'))
def worst(x,t,k=2,g=.5):
    x=x.copy();o=[]
    for _ in range(k):
        i=int(np.argmax(x)); o.append(f'{t[i]:.2f}s:{x[i]:.1f}'); x[abs(t-t[i])<g]=0
    return ' '.join(o)
def ev(x,th): h=x>th; return int((h[1:]&~h[:-1]).sum())
for t in TR:
  for m in MO:
    print('##',t,m)
    for v in 'ABC':
      d=R[t,m][v]; s=v
      for b in ('bass','mid','high'):
        s+=f' | {b} dips>3 {ev(d[b,"tight","dip"],3)} [{worst(d[b,"tight","dip"],d["t"])}] bumps {ev(d[b,"tight","bump"],3)} [{worst(d[b,"tight","bump"],d["t"],1)}]'
      A=d['att']; bad=A[np.argsort(A[:,4])[:2]]; s+=f' | att peak {" ".join(f"{a[1]:.2f}s:{a[4]:.1f}(n{a[3]:.2f})" for a in bad)} lost {(A[:,3]<.7).sum()}/{len(A)}'
      ds=A[np.argsort(-A[:,7])[:2]]; s+=f' dbl {" ".join(f"{a[1]:.2f}s:{a[7]:.2f}" for a in ds)}'
      i=np.argsort(-d['spec'])[:2]; s+=f' | spec {" ".join(f"{d["spec_t"][j]:.1f}s:{d["spec"][j]:.1f}" for j in i)}'
      print(s)
# block-paired B vs C and per-track means
M=pickle.load(open('M.pkl','rb'))
print()
for k in ('spec err mean','bass-vs-mid shift>2ms %','bass-mid sd(<25ms)','att lagsd ms','att double>.5 %','att peak<-2dB %','bass level','joins/s'):
  print(k);
  for v in 'ABC': print('  ',v,' '.join(f'{np.mean([M[k][t,m,v] for m in ms]):6.2f}' for t in TR for ms in (MO[:2],MO[2:])))
for gn,ms in (('tempo',MO[:2]),('key',MO[2:])):
  for p,q in ('AB','AC','BC'):
    for mt in ('spec','bass','mid','high'):
      D=[]
      for t in TR:
        for m in ms:
          for v,sg in ((p,1),(q,-1)): pass
          a,b=[R[t,m][v]['spec'] if mt=='spec' else R[t,m][v][mt,'tight','dip'] for v in (p,q)]
          n=min(len(a),len(b)); k=43 if mt=='spec' else 2000; D+=list((a[:n]-b[:n])[:n//k*k].reshape(-1,k).mean(1))
      D=np.array(D); print(gn,p,q,mt,f'2s-blocks {len(D)} mean {D.mean():+.4f} sd {D.std():.4f} pos {np.mean(D>0):.2f} t {D.mean()/D.std()*len(D)**.5:+.1f}')
