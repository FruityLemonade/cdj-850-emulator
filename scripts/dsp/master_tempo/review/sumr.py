import sys,re,warnings; warnings.filterwarnings('ignore'); from lib import *; import a1,a2,a3,a4; from a1 import lagtrack
from multiprocessing import Pool
def job(a):
  t,c,v=a; o={}; q=a2.job(a); o.update(q[3]); o3=a3.job(a)[3]; o.update({k:o3[k] for k in('120','150','XOdip3%','skew>8%','toneDirt','toneP90','TP','p99.9')})
  s=a4.job(a); m=re.search(r'jumps/s (\S+) .jump. med (\S+) p90 (\S+)',s); o['J/s'],o['Jp90']=float(m[1]),float(m[2+1])
  o['H<-3']=float(re.search(r'H att.*?<-3dB (\S+?)%',s)[1]); o['M<-3']=float(re.search(r'M att.*?<-3dB (\S+?)%',s)[1])
  r=ref(t,c).mean(1); y,sp=load(t,c,v); m=y.mean(1)
  for nm,lo,hi in(('M',200,3000),('H',5000,15000)):      # hit timing, reviewer's method in short form
    from a1 import onsets; er=env(bp(r,lo,hi),6 if nm=='M' else 2); ey=env(bp(m,lo,hi),6 if nm=='M' else 2); N,M=int(.05*SR),int(.03*SR); J=[]
    for p in onsets(bp(r,lo,hi)):
      z=int(p/sp)
      if p<2*N or p+2*N>len(er) or z<2*N or z+2*N>len(ey): continue
      a_=er[p-N:p+N]; b=ey[z-N-M:z+N+M]; cc=S.fftconvolve(np.diff(np.log(b+b.max()*.02)),np.diff(np.log(a_+a_.max()*.02))[::-1],'valid'); J.append((cc.argmax()-M)/SR*1e3)
    J=np.array(J); o[nm+'j95']=np.percentile(abs(J-np.median(J)),95); o[nm+'jit']=(J-np.median(J)).std()
  return t,c,v,o,q[4]
KEY='Mj95 Mjit Hj95 Hjit J/s Jp90 Bfreq% Bdip% Bbump% Brms H<-3 M<-3 Hdbl% Mdbl% T8k T8kp95 T1k T1kp95 rough toneDirt toneP90 120 150 XOdip3% skew>8% TP p99.9 ICrms'.split()
if __name__=='__main__':
  V=sys.argv[1].split(',')
  with Pool(4) as p: R=p.map(job,[(t,c,v) for c in CO for t in T for v in V],chunksize=1)
  full=len(sys.argv)>2
  print('%-22s'%''+' '.join('%6s'%k[:6] for k in KEY))
  if full:
    for t,c,v,o,e in R: print('%-11s%-10s%s'%(t,c,v)+' '.join('%6.2f'%o[k] for k in KEY))
  for g in('tempo','key'):
    for v in V: print('%-6s%-16s'%(g,v)+' '.join('%6.2f'%np.mean([o[k] for t,c,w,o,e in R if w==v and g in c]) for k in KEY))
