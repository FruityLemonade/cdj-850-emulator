from ev import *; from lock import lock; import concurrent.futures as cf, sys, json
RT=(.6,.84,1.16,1.5) if len(sys.argv)<3 else eval(sys.argv[2]); TR=('equazion','energize','stardust','rainbow')
exec(open(sys.argv[1]).read())
def job(a):
    t,r=a; x=load(f'/tmp/w/in_{t}.raw')[:int(SR*(9*max(r,1)))]; return t,r,{n:report(x,(lock(x,r,**k) if k is not None else slim(x,r)),r) for n,k in C.items()}
if __name__=='__main__':
    R={}
    with cf.ProcessPoolExecutor(4) as e:
        for t,r,o in e.map(job,[(t,r) for r in RT for t in TR]):
            for n,v in o.items(): R.setdefault((n,r),[]).append(v); R.setdefault((n,'all'),[]).append(v)
    print(HD)
    for (n,r),v in sorted(R.items(),key=lambda q:(str(q[0][1]),list(C).index(q[0][0]))): print(f'{r!s:5} {n:9}',' '.join('%6.2f'%q for q in np.mean(v,0)))
