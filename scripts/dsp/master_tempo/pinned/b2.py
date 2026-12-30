from v1 import *; from blend import blend; from tail import tails
S=dict(split=lambda x,r:lock(x,r,**KB),slim=lambda x,r:slim(x,r),t7=lambda x,r:blend(x,r),t10=lambda x,r:blend(x,r,top=10000),all=lambda x,r:blend(x,r,top=None),all11=lambda x,r:blend(x,r,top=None,hs_=11),all9=lambda x,r:blend(x,r,top=None,hs_=9))
def q(a):
    r,s,n=a; x=load('/tmp/w/in_rainbow.raw')[s*SR:(s+8)*SR]; y=S[n](x,r)[:int(len(x)/r)]; t=tails(x,y,r)[0]; z=report(x,y,r); return r,s,n,[t[0],t[1],t[2],z[3],z[4],streak(x,y,r,2500,7000)[0],100*noisecorr(x,y,r,7000,14000),*z[11:14]]
if __name__=='__main__':
    print('r start name | hats rms >5ms% recognised% likeness extra% | streak 2.5-7k ringing 7-14k | err top 3')
    with cf.ProcessPoolExecutor(4) as e:
        for r,s,n,o in e.map(q,[(r,s,n) for r in (.6,1.16) for s in (1,16) for n in S]): print(r,s,f'{n:6}',' '.join('%6.2f'%v for v in o),flush=True)
