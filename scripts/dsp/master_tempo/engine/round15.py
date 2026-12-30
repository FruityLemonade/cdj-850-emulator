"""Clips for round 15: the round 14 sound against the complete C version, and +50 % vocals with and without the voice vocoder. Also a blind review set."""
import sys; sys.path.insert(0,'/tmp/x'); from ev import *; import lock as L; from blend import blend; import soundfile as sf, secrets, concurrent.futures as cf; from round8 import MD,fd,G0; from scipy.signal import resample_poly
O='/mnt/project-files/master-tempo-listening/round 15 complete C version/'; RV='/tmp/review19/audio/'; MD['tempo-42%']=(.58,1,1)
J=[('rainbow',14,'tempo-42%',13,19,'Rainbow vocals -42 %'),('rainbow',14,'key_up2',1,7,'Rainbow vocals up 2 semitones'),('rainbow',0,'tempo-16%',1,7,'Rainbow start with drums -16 %'),('equazion',0,'tempo-40%',1.5,7.5,'Equazion 4 -40 %'),('energize',0,'key_down2',1,7,'Energize down 2 semitones'),('stardust',18,'key_up2',1,7,'Stardust up 2 semitones'),('rainbow',14,'tempo+50%',1,7,'Rainbow vocals +50 %')]
def ver(n,x,r,i):
    if n=='py': L.FAST[0]=1; return blend(x,r,cons=7,ov=4)
    if n=='stock':
        (np.clip(x[:,::-1],-1,1)*32767).astype('<i2').tofile(f'/tmp/w/in_s15_{i}.raw'); f=f'/tmp/x/s15_{i}'; subprocess.run(['./run.sh','seg',str(round((r-1)*100,6)),f'in_s15_{i}.raw',f,str(int(len(x)/SR/r)-1)],cwd='/tmp/w',capture_output=True); return load(f)[:,::-1]
    f=f'/tmp/en/r15_{i}_{n}'; np.clip(np.round(np.r_[x,np.zeros((3*SR,2))]*32768),-32768,32767).astype('<i2').tofile(f); subprocess.run([f'/tmp/en/{n}',repr(r),f,f+'o'],capture_output=True); return load(f+'o')[287:]
def j(a):
    i,(t,o,m,s,e,l),K=a; r,u,d=MD[m]; x=load(f'/tmp/w/in_{t}.raw')[int(o*SR):][:int((e*(r if u==d else 1)+6)*SR)]; NM=['stock','hv','host'] if m=='tempo+50%' else ['stock','py','hv']; c={}
    for n in NM:
        v=ver(n,x,r,i); X,Y=env(x,(200,8000)),env(v,(200,8000)); N=min(int(len(X)/r),len(Y))-500; k=np.arange(500,N); W=X[(k*r).astype(int)]; W=W-W.mean(); q=max(range(-400,401,2),key=lambda q:np.dot(W,Y[np.clip(k+q,0,len(Y)-1)])/np.linalg.norm(Y[np.clip(k+q,0,len(Y)-1)]-Y[k].mean())); v=np.pad(v,((max(0,-q*22),0),(0,0)))[max(0,q*22):]; v=resample_poly(v,u,d,axis=0) if u!=d else v; c[n]=fd(v[int(s*SR):int(e*SR)]*G0); assert len(c[n])==int((e-s)*SR),(l,len(v)/SR); sf.write(f'{RV}{i} {l} - {K[i][n]}.wav',c[n],SR,subtype='PCM_16')
    ref=x[int(s*SR*(r if u==d else 1)):int(e*SR*(r if u==d else 1))]; sf.write(f'{RV}{i} {l} - original at normal speed.wav',fd(ref*G0),SR,subtype='PCM_16')
    a,b=NM[1:]; w=np.concatenate([p for _ in(0,1) for n in(a,b) for p in(c[n],np.zeros((SR//2,2)))]); T='with voice vocoder, without it, played twice' if m=='tempo+50%' else 'round 14, C version, played twice'; sf.write(f'{O}{i} {l} - {T}.wav',w,SR,subtype='PCM_16'); return l,[round(float(abs(q).max()),2) for q in c.values()]
if __name__=='__main__':
    os.makedirs(O,exist_ok=True); os.makedirs(RV,exist_ok=True); K={}
    for i,q in enumerate(J,1): lt=list('ABC'); secrets.SystemRandom().shuffle(lt); K[i]=dict(zip(['stock','hv','host'] if i==7 else ['stock','py','hv'],lt))
    open('/tmp/w/key19.txt','w').write(repr(K))
    with cf.ProcessPoolExecutor(3) as e:
        for o in e.map(j,[(i,q,K) for i,q in enumerate(J,1)]): print(*o)
