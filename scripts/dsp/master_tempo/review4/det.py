from common import *; from ev import *
# worst events + kick redo (mono-thread)
for m in M:
  acc={v:[] for v in 'ABCDE'}
  for t in T:
    er=env(ref(t),BE['kick']);on=onsets(er,True)
    for v in 'ABCDE':
      R=meas(er,env(out(t,m,v),BE['kick']),SP[m],on)
      if len(R)<4: continue
      R[:,1]-=np.median(R[:,1]);acc[v].append(R)
      j=[(round(float(r[6]*(1 if 'tempo' in m else 1/(SP[m]))) if 0 else float(r[6]),2),round(float(r[2]),1),round(float(r[3]),1),round(float(r[5]),2)) for r in R if r[2]<-2 or r[5]>.3 or abs(r[3])>2]
      print(m,t[:6],v,summ(R),j[:4])
  for v in acc: print(' ALLK',m,v,summ(np.vstack(acc[v])))
