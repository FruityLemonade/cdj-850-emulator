from ev import *; import lock as L, blend as BL; from v1 import *; from blend import blend; import b3
o=lambda **k:(lambda x,r:(L.FAST.__setitem__(0,1),blend(x,r,cons=7,ov=4,**k))[1])
S=dict(final=o(),live=o(opt=dict(lev=False),sumlev='live'),adv=o(opt=dict(lev=False,adv=True),sumlev='live'),fix=o(opt=dict(lev=False,adv=True),sumlev=()))
b3.S.clear(); b3.S.update(S)
def q(a):
    r,s,n=a; v=b3.q(a); x=load('/tmp/w/in_rainbow.raw')[s*SR:(s+8)*SR]; y=S[n](x,r)[:int(len(x)/r)]; return *v,[10*np.log10((env(y,b)**2).mean()/(env(x,b)**2).mean()) for b in((2800,3300),(3300,4000))],BL.GAIN.get(r)
if __name__=='__main__':
    with cf.ProcessPoolExecutor(4) as e:
        for r,s,n,v,d,g in e.map(q,[(r,s,n) for r,s in eval(sys.argv[1]) for n in S]): print('%.2f'%r,s,f'{n:5}',' '.join('%5.1f'%k for k in v),'| 2.8-3.3k, 3.3-4k',np.round(d,1),flush=True); g is None or n!='fix' or print('   gains dB',np.round(20*np.log10(g),1))
