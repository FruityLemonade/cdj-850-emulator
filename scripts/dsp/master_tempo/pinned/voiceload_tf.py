from ev import *; from scipy.signal import csd,welch
x=load('/tmp/w/in_rainbow.raw').sum(1); y=load(__import__('sys').argv[1]).sum(1); n=min(len(x),len(y)); f,c=csd(x[:n],y[:n],44100,nperseg=4096); _,p=welch(x[:n],44100,nperseg=4096); h=c/p
for q in(60,150,200,250,280,310,330,350,370,400,450,600,1000,2000,3000,4000,5000,6000,7000,8000): i=int(round(q*4096/44100)); print(q,round(20*np.log10(abs(h[i])),1),end=' | ')
