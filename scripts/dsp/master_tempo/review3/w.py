from c import *;import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p,pickle
R=pickle.load(open('r.pkl','rb'))[4]
b=S.butter(4,[1000,6000],'bp',fs=sr,output='sos')
f,ax=p.subplots(6,2,figsize=(20,18))
for j,(c,a,d) in enumerate([('key_up2',11.0,.12),('key_down2',33.95,.5)]):
  for i,l in enumerate(['ref']+list('ABCDE')):
    if l=='ref':x=ref.mean(1);sp=1;o=0
    else:x=load(c,l).mean(1);sp=SP[c];o=np.polyval(R[c,l]['map'],a)
    y=S.sosfiltfilt(b,x);s=int((a+o)/sp*sr);z=y[s:s+int(d/sp*sr)];ax[i,j].plot(np.arange(len(z))/sr*1000*sp,z,lw=.7);ax[i,j].set_title(c+' '+l)
p.tight_layout();p.savefig('w.png',dpi=55)
