"""Tables for engine.c"""
import numpy as np
from scipy.signal import firwin,butter
def a(t,n,v,w=0): v=np.asarray(v).ravel(); print(f'static const {t} {n}[{len(v)}] = {{'+','.join(str(int(q)) for q in np.round(v))+'};')
print('#include <stdint.h>')
k=np.arange(768); w=np.exp(-2j*np.pi*k/1024); a('int32_t','TW',np.stack([w.real,w.imag],1)*(2**31-1))
for l in(9,8): a('uint16_t',f'REV{l}',[int(f'{i:0{l}b}'[::-1],2) for i in range(1<<l)]); a('int32_t',f'WIN{l}',(.5-.5*np.cos(2*np.pi*np.arange(1<<l)/(1<<l)))*(2**31-1))
a('int32_t','ISQ',[min(2**31-1,2**29/np.sqrt((max(i,1)+.5)*2**20*2**32)*2**32) for i in range(1024)])
a('uint32_t','ATN',np.arctan(np.arange(1026)/1024)/(2*np.pi)*2**32); a('int32_t','SC',np.sin(2*np.pi*np.arange(1282)/1024)*(2**31-1))
q15=lambda h:np.clip(np.round(h*32768),-32768,32767)
# crossover: x -> 1/16 rate (96 taps, first one zero, centre at tap 48), then the 350 Hz cut (27 taps, evens out the first filter's droop), then back up (4 taps for each of 16 phases)
from fl import ls
d=ls(63,430); a('int16_t','D16',q15(np.r_[0,d]))
h=firwin(49,350,fs=2756.25); a('int32_t','C350',h*2**31)
u=np.r_[ls(63,430)*16,0]; u=np.r_[0,u][:64]            # centre at 32
a('int32_t','UP16',np.array([[u[32+f-16*(j-1)] if 0<=32+f-16*(j-1)<64 else 0 for j in range(4)] for f in range(16)])*2**29)
# detectors
a('int16_t','D8',q15(np.r_[firwin(47,2400,fs=44100),0])); t=firwin(31,2700,fs=44100,pass_zero=False); a('int16_t','HP',q15(np.r_[t,0]))
def bq(n,s): b,c=s[0][:3],s[0][4:]; a('int32_t',n,np.r_[b,c]*2**29)
bq('BL',butter(2,160,'low',fs=2756.25,output='sos')); bq('BM',butter(2,250,'high',fs=5512.5,output='sos'))
a('uint16_t','LOG',256*np.log2(1+np.arange(257)/256))
# halving the rate (flat to 7 kHz, folds only above it), 7 kHz cut at half rate, doubling
a('int16_t','H2',q15(np.r_[firwin(23,11025,fs=44100),0])); a('int16_t','L7',q15(np.r_[firwin(47,7300,fs=44100),0])); u=np.r_[firwin(15,11025,fs=44100)*2,0]; a('int16_t','U2A',q15(u[0::2]/2)); a('int16_t','U2B',q15(u[1::2]/2))
a('int16_t','H32',q15(np.r_[firwin(21,3200,fs=11025,pass_zero=False),0,0,0]))
# fades: 17 values of likeness from -0.6 to 1, 65 places
F=np.arange(65)/64; f=.5-.5*np.cos(np.pi*F); a('int16_t','FADE',[[min(32767,32768*g/np.sqrt(g*g+(1-g)**2+2*g*(1-g)*r)) for g in f] for r in np.arange(17)/10-.6])
l4=firwin(63,4300,fs=44100); a('int16_t','L4',q15(np.r_[0,l4])); u=firwin(63,5000,fs=44100)*4; a('int16_t','U4',q15(np.array([[u[k+60-4*n] if 0<=k+60-4*n<63 else 0 for n in range(16)] for k in range(4)])))
fh=np.arange(257)*22050/1024; G=10**(np.interp(fh,[0,300,350,420,600,2900,3200,3700,7000],[1.4,1.4,1.4,.6,.2,.3,1.3,.6,.6])/20)*np.clip((5500-fh)/150,0,1); a('int32_t','GH',np.minimum(G*2**30,2**31-1))
a('int32_t','GL',10**(np.interp(np.arange(129)*2756.25/256,[0,150,250,350,1400],[0,.2,.8,1.4,1.4])/20)*2**30)
a('uint8_t','MASK',[255/(1+2.25*2**(-(i-64)/8)) for i in range(129)])
