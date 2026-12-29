from render import *
from scipy.signal import resample_poly
def kj(a):
    t,st=a; r=49/55 if st>0 else 55/49; s='-10.90909' if st>0 else '12.244898'; u,dn=(49,55) if st>0 else (55,49)
    x=load(f'in_{t}.raw'); on=merge(onsets(x)); low=[int(q[0]) for q in on if q[2]=='low']; row=[]; log=[]
    V=[('1',load(f'rend/st_{t}_{s}.raw')[:,::-1]),('2',wsola2(x,r,on,wp=10)[0]),('3',pv2(x,r,on,split_reset=True)[0]),('4',hybrid2(x,r,on,fc=150)[0])]
    for nm,y in V:
        T,C=timing(x,y,r,0,low,90 if nm=='1' else 40); lag=int(np.median(T)*SR/1000); D=dist(x,y,r,lag); y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]
        z=resample_poly(y,u,dn,axis=0); e=z[SEC[t]*SR:(SEC[t]+12)*SR]*GAIN; assert len(e)==12*SR
        n=len(e); row+=[e*(np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441))[:,None],np.zeros((int(.8*SR),2))]
        log.append(f'{t} {st:+} v{nm} err '+' '.join('%.1f'%v for v in D)+f' attack {np.percentile(T,95)-np.percentile(T,5):.1f} match {C.mean():.3f} peak {abs(e).max():.2f}')
    d=OUT+'key shift/'; os.makedirs(d,exist_ok=True)
    sf.write(f'{d}{NAME[t]} {"up" if st>0 else "down"} 2 semitones - stock, 2, 3, 4 in a row.wav',np.clip(np.concatenate(row[:-1]),-1,1),SR,subtype='PCM_16'); return log
if __name__=='__main__':
    # pitch check: 440 Hz must come out 2 semitones higher
    q=.3*np.sin(2*np.pi*440*np.arange(SR*6)/SR); y=resample_poly(pv2(np.stack([q,q],1),49/55,[],lock=False)[0],49,55,axis=0)[SR:SR*3,0]; print('440 ->',np.argmax(abs(np.fft.rfft(y*np.hanning(len(y)))))/2)
    with cf.ProcessPoolExecutor(3) as e:
        for l in e.map(kj,[(t,s) for t in NAME for s in(2,-2)]): print('\n'.join(l))
