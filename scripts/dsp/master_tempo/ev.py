import sys; from algs import *; from mets import *
from alg import pv,wsola
import concurrent.futures as cf
ALG={'wsola-proto':lambda x,r,on:wsola(x,r,10,32,10)[0],'pv-proto':lambda x,r,on:pv(x,r),
'wsola2':lambda x,r,on:wsola2(x,r,on)[0],'wsola2-nodrum':lambda x,r,on:wsola2(x,r,on,drums=False)[0],
'pv2':lambda x,r,on:pv2(x,r,on)[0],'pv2-nolock':lambda x,r,on:pv2(x,r,on,lock=False)[0],'pv2-2048':lambda x,r,on:pv2(x,r,on,N=2048)[0]}
for w_ in(4,7,10): ALG[f'w2-p{w_}']=lambda x,r,on,w_=w_:wsola2(x,r,on,wp=w_)[0]
ALG['w2-D14p7']=lambda x,r,on:wsola2(x,r,on,wp=7,D=14)[0]
for nm,k in dict(h180={},h250=dict(fc=250),h120=dict(fc=120),hNL=dict(lock=False),hN2=dict(N=2048),hD20=dict(D=20,wn=12),hD10=dict(D=10,wn=7),hp5=dict(wp=5)).items(): ALG[nm]=lambda x,r,on,k=k:hybrid(x,r,on,**k)[0]
for nm,k in dict(k180={},k150=dict(fc=150),k120=dict(fc=120),k250=dict(fc=250),k180N2=dict(N=2048),k180p=dict(pre=2048),k180N3=dict(N=3072,ov=4) ,k180pp=dict(pre=2048,post=2048)).items():
    k.pop('ov',0); ALG[nm]=lambda x,r,on,k=k:hybrid2(x,r,on,**k)[0]
for nm,k in dict(ps=dict(split_reset=True),ps3k=dict(split_reset=True,N=3072),p0p=dict(kmin=0,pre=2048),p0pp=dict(kmin=0,pre=2048,post=2048),p200pp=dict(pre=2048,post=2048),p3k=dict(N=3072,kmin=0,pre=1536,post=1536),p2k=dict(N=2048,kmin=0,pre=1024,post=1024)).items(): ALG[nm]=lambda x,r,on,k=k:pv2(x,r,on,**k)[0]
def job(a):
    t,s,names=a; r=1+s/100; x=load(f'in_{t}.raw')[:31*SR]; on=merge(onsets(x)); low=[int(q[0]) for q in on if q[2]=='low']; o=[]
    for c in names:
        if c=='stock': y=load(f'st_{t}_{s}.raw')[:int(30.5*SR/r)][:,::-1]; 
        else: y=ALG[c](x,r,on)
        lag=0
        T,C=timing(x,y,r,0,low,90 if c=='stock' else 40); lag=int(np.median(T)*SR/1000)
        T=T-np.median(T); q=np.percentile(T,[5,95])
        o.append(f'{t:9}{s:3} {c:14}'+' err '+' '.join('%6.1f'%v for v in dist(x,y,r,lag))+' | kick p5-95 %4.1f std %4.1f match %.3f | lvl '%(q[1]-q[0],T.std(),C.mean())+' '.join('%5.1f'%v for v in level(x,y)))
    return o
if __name__=='__main__':
    names=sys.argv[1].split(','); jobs=[(t,s,[c]) for c in names for t in('equazion','energize','stardust') for s in((6,-8) if len(sys.argv)<3 else [int(sys.argv[2])])]
    wsola2(np.random.randn(SR*3,2)*.1,1.06)
    print('spectral error dB: bass lowmid mid(long) mid(short) hi(short)')
    with cf.ProcessPoolExecutor(4) as e:
        for r in e.map(job,jobs): print('\n'.join(r),flush=True)
