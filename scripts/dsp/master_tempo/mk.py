import sys; from algs import *; from mets import *; from scipy.signal import resample_poly
import concurrent.futures as cf, importlib, os
NM=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust'); SEC=dict(equazion=27,energize=14,stardust=27); G=10**(-5/20)
CO={'tempo+6%':(1.06,'6'),'tempo-8%':(.92,'-8'),'key_up2':(49/55,'-10.90909'),'key_down2':(55/49,'12.244898')}
def gen(v,x,r,t,s):
    if v=='B': return load(f'rend/st_{t}_{s}.raw')[:,::-1]
    if v=='C': return wsola2(x,r,merge(onsets(x)),wp=10)[0]
    if v=='A': return hybrid2(x,r,merge(onsets(x)),fc=150)[0]
    if v=='D': return pv2(x,r,merge(onsets(x)),split_reset=True)[0]
    import new,heal,algs2; return getattr(algs2,v)(x,r) if v.startswith('cand') else new.VAR[v](x,r)
def job(a):
    t,v,cs=a; x=load(f'in_{t}.raw'); on=merge(onsets(x)); low=[int(q[0]) for q in on if q[2]=='low']
    np.save(f'out/{NM[t]}__reference_original.npy',(x[SR:42*SR]*G).astype('f4')); np.save(f'out/{NM[t]}__reference_original_keyshift_section.npy',(x[SEC[t]*SR:(SEC[t]+12)*SR]*G).astype('f4'))
    for c in cs:
        r,s=CO[c]; y=gen(v,x,r,t,s)
        T,_=timing(x,y,r,0,low,90 if v=='B' else 40); lag=int(np.median(T)*SR/1000); y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]
        if 'tempo' in c: y=y[int(SR/r):int(SR/r)+int(41/r*SR)]
        else:
            u,d=(49,55) if r<1 else (55,49); z=resample_poly(y,u,d,axis=0); y=z[SEC[t]*SR:(SEC[t]+12)*SR]
        np.save(f'out/{NM[t]}__{c}__{v}.npy',(y*G).astype('f4'))
if __name__=='__main__':
    os.environ['OPENBLAS_NUM_THREADS']='1'
    try:
        import new; new.warm()
    except ImportError: pass
    with cf.ProcessPoolExecutor(4) as e: list(e.map(job,[(t,v,tuple(CO)) for v in sys.argv[1].split(',') for t in NM]))
