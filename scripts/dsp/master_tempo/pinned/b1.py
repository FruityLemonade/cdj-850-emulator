from v1 import *; from blend import blend
C.clear(); C.update(split=lambda x,r:lock(x,r,**KB),mix=lambda x,r:mix(x,r,thr=(.5,.6)),steady=lambda x,r:blend(x,r),pulse=lambda x,r:blend(x,r,opt=dict(sync=5.,steer=15.)))
def jj(a): return job(a)
if __name__=='__main__':
    with cf.ProcessPoolExecutor(4) as e:
        for r,n,o in e.map(jj,[(r,n) for r in eval(sys.argv[1]) for n in C]): print(r,f'{n:6}',' '.join('%5.1f'%v for v in o),flush=True)
