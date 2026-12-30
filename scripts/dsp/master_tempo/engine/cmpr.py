import sys; sys.path.insert(0,'/tmp/x'); from ev import *; import lock as L; from blend import blend; from voice import pulse; from streak import streak; from tail import tails; import concurrent.futures as cf
OFF=dict(rainbow=13,stardust=16,energize=4,equazion=4); D=12
def one(a):
    t,r,n=a; o=OFF[t]; f=f'/tmp/en/py_{t}_{r}.npy'; x=load(f'/tmp/w/in_{t}.raw')[o*SR:(o+D)*SR]
    if n=='py':
        if os.path.exists(f): y=np.load(f)
        else: L.FAST[0]=1; y=blend(x,r,cons=7,ov=4,opt=dict(lev=False,adv=True),sumlev=()); np.save(f,y.astype(np.float32))
        i=''
    else:
        g=f'/tmp/en/s_{t}'; z=np.r_[x,np.zeros((3*SR,2))]; np.clip(np.round(z*32768),-32768,32767).astype('<i2').tofile(f'{g}_{r}.raw'); i=subprocess.run(['/tmp/en/host',repr(r),f'{g}_{r}.raw',f'{g}_{r}_o.raw'],capture_output=True,text=True).stderr.strip(); y=load(f'{g}_{r}_o.raw')[159:]
    m=int(len(x)/r)-SR//2; y=y[:m]; p=report(x,y,r); k=[streak(x,y,r,*b)[0] for b in((400,1000),(1000,2500),(2500,6000))]
    lv=[10*np.log10((env(y,b)**2).mean()/(env(x,b)**2).mean()) for b in((40,120),(120,250),(250,450),(450,1000),(1000,2500),(2500,4000),(4000,7000),(7000,14000))]
    return t,r,n,p,k,pulse(x,y,1000,2500),lv,i
if __name__=='__main__':
    J=[(t,r,n) for t in sys.argv[1].split(',') for r in eval(sys.argv[2]) for n in(('py','c') if len(sys.argv)<4 else sys.argv[3].split(','))]
    print('peak | hat p90 like extra | mid p90 extra | kick p90 extra | err x5 | holes lo hi bump | streak x3 | pulse | levels 40 120 250 450 1k 2.5k 4k 7k')
    with cf.ProcessPoolExecutor(4) as e:
        for t,r,n,p,k,pl,lv,i in e.map(one,J): f=lambda v:' '.join('%5.1f'%q for q in v); print(f'{t[:7]:8}{r:5} {n:3}',f(p[1:2]),'|',f(p[2:5]),'|',f(p[5:7]),'|',f(p[7:9]),'|',f(p[9:14]),'|',f(p[14:]),'|',f(k),'|',f([pl]),'|',f(lv),'\n   '+i if i else '',flush=True)
