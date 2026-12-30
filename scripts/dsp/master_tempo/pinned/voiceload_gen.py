import numpy as np
from scipy.signal import firwin
def a(t,n,v): print(f'static const {t} {n}[{len(v)}] = {{'+','.join(str(int(q)) for q in v)+'};')
print('#include <stdint.h>')
k=np.arange(768); w=np.exp(-2j*np.pi*k/1024); a('int32_t','TW',np.round(np.stack([w.real,w.imag],1).ravel()*(2**31-1)))
for l in(10,8): a('uint16_t',f'REV{l}',[int(f'{i:0{l}b}'[::-1],2) for i in range(1<<l)]); a('int32_t',f'WIN{l}',np.round((.5-.5*np.cos(2*np.pi*np.arange(1<<l)/(1<<l)))*(2**31-1)))
a('int32_t','ISQ',[min(2**31-1,2**29/np.sqrt((max(i,1)+.5)*2**20*2**32)*2**32) for i in range(1024)])
h=firwin(15,.5)*2; a('int32_t','HB',np.round(h[[0,2,4,6]]*2**14)); a('int32_t','LP',np.round(firwin(16,.8)*(2**31-1)))
e=np.unique(np.round(np.geomspace(8,512,28)).astype(int)); e=list(e)+[9999]*(30-len(e)); e[0]=0; a('uint16_t','EDGE',e)
a('uint32_t','ATN',np.round(np.arctan(np.arange(1026)/1024)/(2*np.pi)*2**32)); a('int32_t','SC',np.round(np.sin(2*np.pi*np.arange(1282)/1024)*(2**31-1)))

fh=np.arange(513)*22050/1024; fl=np.arange(129)*2756.25/256; up=lambda f:np.sin(np.pi/2*np.clip((f-300)/100,0,1)); eq=lambda f:10**(np.interp(f,[0,2600,3000,3200,3400,3800,7000],[.4,.4,.5,.4,.4,.4,.4])/20)*0+1
h15=firwin(15,.5)*2; h15[1::2]=0; h15[7]=1; H=lambda f:np.array([abs(np.sum(h15/2*np.exp(-2j*np.pi*q*np.arange(15)/44100))) for q in f]); droop=H(fh)**2
a('int32_t','GH',np.minimum(up(fh)*10**(np.interp(fh,[1000,2000,3000,4000,5000,6000,7000,8000],[.1,.4,.9,1.5,2.5,3.7,5.4,7.5])/20)*np.minimum(1/droop,1.95)*np.clip((9000-fh)/1000,0,1)*2**30,2**31-1)); a('int32_t','GL',np.sqrt(1-up(fl)**2)*2**30)
h=firwin(64,900,fs=44100)*16; a('int32_t','PF',np.round(np.concatenate([h.reshape(4,16).T.ravel(),np.zeros(4)])*2**28))
