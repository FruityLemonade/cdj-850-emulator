"""Final candidate: version A with consonants kept sharp, half the vocoder frames and the quick join search. Clips against stock, and against A."""
from ev import *; import lock as L; from blend import blend; import soundfile as sf, concurrent.futures as cf; from round8 import MD,fd,G0; from scipy.signal import resample_poly
O='/mnt/project-files/master-tempo-listening/round 14 combined version/'; MD['tempo-42%']=(.58,1,1)
J=[('rainbow',14,'tempo-42%',13,19,'Rainbow vocals -42 %'),('rainbow',14,'key_up2',1,7,'Rainbow vocals up 2 semitones'),('rainbow',0,'tempo-16%',1,7,'Rainbow start with drums -16 %'),('equazion',0,'tempo-40%',1.5,7.5,'Equazion 4 -40 %'),('energize',0,'key_down2',1,7,'Energize down 2 semitones'),('stardust',18,'key_up2',1,7,'Stardust up 2 semitones')]
def j(a):
    i,(t,o,m,s,e,l)=a; r,u,d=MD[m]; x=load(f'/tmp/w/in_{t}.raw')[int(o*SR):][:int((e*(r if u==d else 1)+4)*SR)]; L.FAST[0]=1; y=blend(x,r,cons=7,ov=4); f=f'/tmp/x/s14_{i}'
    (np.clip(x[:,::-1],-1,1)*32767).astype('<i2').tofile(f'/tmp/w/in_s14_{i}.raw'); subprocess.run(['./run.sh','seg',str(round((r-1)*100,6)),f'in_s14_{i}.raw',f,str(int(len(x)/SR/r)-1)],cwd='/tmp/w',capture_output=True); z=load(f)[:,::-1]; c=[]
    for v in(z,y):
        X,Y=env(x,(200,8000)),env(v,(200,8000)); n=min(int(len(X)/r),len(Y))-500; k=np.arange(500,n); W=X[(k*r).astype(int)]; W=W-W.mean(); q=max(range(-400,401,2),key=lambda q:np.dot(W,Y[np.clip(k+q,0,len(Y)-1)])/np.linalg.norm(Y[np.clip(k+q,0,len(Y)-1)]-Y[k].mean())); v=np.pad(v,((max(0,-q*22),0),(0,0)))[max(0,q*22):]; v=resample_poly(v,u,d,axis=0) if u!=d else v; c.append(fd(v[int(s*SR):int(e*SR)]*G0)); assert len(c[-1])==int((e-s)*SR),(l,len(v)/SR)
    w=np.concatenate([p for _ in(0,1) for b in c for p in(b,np.zeros((SR//2,2)))]); assert abs(w).max()<1; sf.write(f'{O}{i} {l} - stock, combined, played twice.wav',w,SR,subtype='PCM_16'); return l,'ok',[round(float(abs(b).max()),2) for b in c]
if __name__=='__main__':
    os.makedirs(O,exist_ok=True)
    with cf.ProcessPoolExecutor(3) as e:
        for o in e.map(j,list(enumerate(J,1))): print(*o)
