from lib import *
import pickle
R=pickle.load(open('r.pkl','rb'))
from scipy.ndimage import uniform_filter1d as uf
FT={'tempo+6%':1,'tempo-8%':1,'key_up2':49/55,'key_down2':55/49}
print('doubles >.5 (hi-freq copy 3-25ms from hit) with neighbour energy excess>2dB, by mode')
for (t,m),x in R.items():
    s=''
    for v in 'ABC':
        A=x[v]['att']; g=(A[:,7]>.5)&((A[:,5]>2)|(A[:,6]>3)); s+=f' {v}: dbl {(A[:,7]>.5).sum()} dbl+exc {g.sum()} pre>6 {(A[:,6]>6).sum()} {np.round(A[g][:,1]*FT[m],2)[:6]}|'
    print(t[:5],m,s)
print('clean-segment NCC and gain per band, low/mid/high')
for m in MO:
  for v in 'ABC':
    s=''
    for b in ('low','mid','high'):
      N=[];G=[]
      for t in TR:
        o=np.load(f'tr_{t[:3]}_{m}_{v}_{b}.npy'); p=o[:,0]*(SPD[m]-1)+o[:,1]
        same=np.r_[False,False,(abs(p[2:-2]-p[:-4])<2)&(abs(p[4:]-p[2:-2])<2),False,False]
        N.append(np.median(o[same,2])); G.append(np.median(10*np.log10(o[same,3]/o[same,4])))
      s+=f' {b}: ncc {np.round(N,4)} gain {np.round(G,3)}'
    print(m,v,s)
def show(t,m,v,ft,b=(1500,None)):
    y=bp(load(t,m,v),*b); r=bp(ref(t),*b); c0=ft/FT[m]; d=R[t,m][v]; A=d['att']; a=A[np.argmin(abs(A[:,1]-c0))]
    e=lambda x,c:(10*np.log10(uf((x[c-1800:c+2200]**2).sum(1),88)+1e-8))[88::132].round().astype(int)
    print(t,m,v,ft,'att',a.round(2)); print(' y',*e(y,int(a[1]*SR+a[2]*44.1))); print(' r',*e(r,int(a[0]*SR)))
import sys
for q in [('Equazion 4','tempo-8%','A',29.05),('Equazion 4','tempo-8%','C',26.72),('Equazion 4','key_up2','A',26.92*49/55),('Equazion 4','key_up2','B',36.06*49/55),('Energize','tempo-8%','A',27.01),('Energize','key_up2','A',24.86*49/55),('Rainbow in the Sky','key_up2','A',14.43*49/55),('Energize','key_down2','A',38.35),('Energize','key_down2','B',38.35),('Stardust','key_down2','A',21.51),('Stardust','key_down2','C',21.51)]: show(*q)
