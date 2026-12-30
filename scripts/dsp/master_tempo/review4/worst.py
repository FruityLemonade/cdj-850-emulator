from common import *
for t in T:
  for m in M:
    q=[]
    for k in ('mid','hat'):
      d=np.load(f'ev_{t}_{m}.npz')
      for v in 'ABCDE':
        R=d[f'{v}_{k}']
        if len(R)<4: continue
        md=np.median(R[:,1]);sc=1 if 'tempo' in m else SP[m]
        for r in R:
          b=max(-r[2]/3,r[4]/.35,r[5]/.35,abs(r[1]-md)/15)
          tt=r[6]*(1 if 'tempo' in m else {'key_up2':49/55,'key_down2':55/49}[m])
          q.append((b,v,k,round(tt,2),f'pk{r[2]:.1f} pre{r[4]:.2f} dbl{r[5]:.2f} t{r[1]-md:.0f}'))
    q.sort(reverse=True,key=lambda z:z[0]);print(t[:6],m,[z[1:] for z in q[:5]])
