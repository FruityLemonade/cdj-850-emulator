from lib import *
for v in 'ABC':
  for t,m in [('Ene','key_up2'),('Rai','tempo+6%')]:
    M=[m2 for m2 in MO if m2==m][0]
    print(v,t,m)
    for b in ['low','mid','high']:
      o=np.load(f'tr_{t}_{m}_{v}_{b}.npy'); o=o[(o[:,0]>10*SR)&(o[:,0]<11*SR)]
      p=o[:,0]*(SPD[m]-1)+o[:,1]
      print(b,' '.join(f'{a/44.1:.1f}{"" if n>.99 else "~"}' for a,n in zip(p,o[:,2])))
