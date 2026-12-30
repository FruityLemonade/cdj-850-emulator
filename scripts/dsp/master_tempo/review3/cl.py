from c import *;import pickle
R=pickle.load(open('r.pkl','rb'))[4]
# bass inst-frequency / level steadiness, stereo channel time agreement, percussion peak loss per event, clicks
def bass(x,pos):
    out=[]
    for lo,hi in((40,75),(75,130)):
        z=S.hilbert(S.sosfiltfilt(S.butter(3,[lo,hi],'bp',fs=sr,output='sos'),x));a=20*np.log10(abs(z)+1e-6);z2=z
        f=np.unwrap(np.angle(z));out.append((np.interp(pos,np.arange(len(x)),a),np.interp(pos[:-1],np.arange(len(x)),f)))
    return out
t=np.arange(.3,29,.005);r0=bass(ref.mean(1),t*sr)
hr=S.butter(4,9000,'hp',fs=sr,output='sos')
def click(x):
    z=abs(S.sosfiltfilt(S.butter(4,16500,'hp',fs=sr,output='sos'),x));z=z[:int(len(z)*28/41)];return z.max()/np.median(z)
print('ref click',click(ref.mean(1)))
def onsets(x):
    z=S.sosfiltfilt(S.butter(4,[2000,12000],'bp',fs=sr,output='sos'),x)**2;z=S.fftconvolve(z,np.hanning(132)/66,'same');return z
z0=onsets(ref.mean(1));a=int(29.6*sr);pk,_=S.find_peaks(z0[a:int(39.2*sr)],height=np.percentile(z0[a:],97),distance=int(.09*sr));pk=pk+a
for c in CASES:
    for l in 'ABCDE':
        x=load(c,l);m=x.mean(1);p=R[c,l]['map'];pos=(t+np.polyval(p,t))/SP[c]*sr;s=[]
        for (A,F),(A0,F0) in zip(bass(m,pos),r0):
            d=A-A0;k=np.ones(200)/200;d=d-np.convolve(d,k,'same');s.append('%.2f/%.1f'%(np.median(abs(d)),np.percentile(abs(d),99)))
        z=onsets(m);g=[];w=[];tm=[]
        for q in pk:
            o=int((q/sr+np.polyval(p,q/sr))/SP[c]*sr);k=int(.025*sr);y=z[o-k:o+k];i=y.argmax();g.append(10*np.log10(y.max()/z0[q]));tm.append((i-k)/sr*1000)
            pre=lambda zz,u:10*np.log10(zz[u-int(.02*sr):u-int(.005*sr)].mean()/zz[u]);w.append(pre(z,o-k+i)-pre(z0,q))
        g=np.array(g)
        # stereo: corr of L/R phase coherence in 200-5k
        print(c,l,'bass dB med/p99 40-75 %s 75-130 %s'%tuple(s),'perc peak %.1f p10 %.1f; >3dB lost %.0f%%; pre-energy %+.1f; time jitter sd %.1fms'%(g.mean(),np.percentile(g,10),100*(g<-3).mean(),np.mean(w),np.std(tm)),'click %.0f'%click(m))
