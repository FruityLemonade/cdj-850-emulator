from common import *
print('per band: medNCC | frac NCC<.8 | IQR/sd lag ms ; then lowband-vs-high desync median|d|, p95; drift slope ms over file')
for t in T:
  for m in M:
    d=np.load(f'lag_{t}_{m}.npz')
    for v in 'ABCDE':
      s=f'{t[:6]:7}{m:10}{v} ';Ls=[]
      for i in range(5):
        ts,L,C,E=d[f'{v}{i}'];ok=(E>np.nanmax(E)*1e-4)&np.isfinite(L);g=ok&(C>.8);Ls.append(np.where(g,L,np.nan))
        s+=f'| {np.nanmedian(C[ok]):.3f} {np.mean(C[ok]<.8)*100:3.0f}% {np.nanmedian(L[g]):5.1f} {np.nanpercentile(L[g],5):4.0f}..{np.nanpercentile(L[g],95):3.0f} '
      for (a,b) in [(0,2),(1,3)]:
        q=np.abs(Ls[a]-Ls[b]);q=np.abs((Ls[a]-Ls[b]));q=q[np.isfinite(q)];s+=f'| ds {np.median(q):4.1f} {np.percentile(q,95):4.0f}'
      print(s)
