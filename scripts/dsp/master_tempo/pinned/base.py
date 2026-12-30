from ev import *; from lock import lock; import concurrent.futures as cf, sys
RT=(.5,.84,1.16,1.5); TR=('equazion','energize','stardust','rainbow')
def job(a):
    t,r=a; x=load(f'/tmp/w/in_{t}.raw')[:int(SR*min(40,17*max(r,1)))]; o={}
    for n,f in dict(stock=lambda:stock(t,r),slim=lambda:slim(x,r),rubber=lambda:rb(x,r),bungee=lambda:bun(x,r),signal=lambda:sig(x,r),lock=lambda:lock(x,r)).items():
        try: o[n]=report(x,f(),r)
        except Exception as e: o[n]=repr(e)
    return t,r,o
if __name__=='__main__':
    R={}
    with cf.ProcessPoolExecutor(4) as e:
        for t,r,o in e.map(job,[(t,r) for r in RT for t in TR]):
            for n,v in o.items():
                if isinstance(v,str): print(t,r,n,v[:200])
                else: R.setdefault((r,n),[]).append(v)
    print(HD)
    for (r,n),v in R.items(): print(f'{r:5} {n:7}',' '.join('%6.2f'%q for q in np.mean(v,0)))
