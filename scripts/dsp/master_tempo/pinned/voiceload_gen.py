import numpy as np
from scipy.signal import firwin
def a(t,n,v): print(f'static const {t} {n}[{len(v)}] = {{'+','.join(str(int(q)) for q in v)+'};')
print('#include <stdint.h>')
k=np.arange(768); w=np.exp(-2j*np.pi*k/1024); a('int32_t','TW',np.round(np.stack([w.real,w.imag],1).ravel()*(2**31-1)))
for l in(10,8): a('uint16_t',f'REV{l}',[int(f'{i:0{l}b}'[::-1],2) for i in range(1<<l)]); a('int32_t',f'WIN{l}',np.round((.5-.5*np.cos(2*np.pi*np.arange(1<<l)/(1<<l)))*(2**31-1)))
a('int32_t','ISQ',[min(2**31-1,2**29/np.sqrt((max(i,1)+.5)*2**20*2**32)*2**32) for i in range(1024)])
h=firwin(15,.5)*2; a('int32_t','HB',np.round(h[[0,2,4,6]]*2**14)); a('int32_t','LP',np.round(firwin(16,.8)*(2**31-1)))
e=np.unique(np.round(np.geomspace(8,512,28)).astype(int)); e=list(e)+[9999]*(30-len(e)); e[0]=0; a('uint16_t','EDGE',e)
