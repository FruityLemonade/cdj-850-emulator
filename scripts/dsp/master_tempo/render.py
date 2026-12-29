import sys,os,soundfile as sf; from algs import *; from mets import *
import concurrent.futures as cf
OUT='/mnt/project-files/master-tempo-listening/'
NAME=dict(equazion='Equazion 4',energize='Energize',stardust='Stardust'); SEC=dict(equazion=27,energize=14,stardust=27)
GAIN=10**(-5/20)
def job(a):
    t,s=a; r=1+s/100; x=load(f'in_{t}.raw'); on=merge(onsets(x)); low=[int(q[0]) for q in on if q[2]=='low']
    V=[('1 stock',load(f'rend/st_{t}_{s}.raw')[:,::-1]),('2 waveform matching',wsola2(x,r,on,wp=10)[0]),('3 phase vocoder',pv2(x,r,on,split_reset=True)[0]),('4 combined',hybrid2(x,r,on,fc=150)[0])]
    log=[]; tag=f'{NAME[t]} {"+" if s>0 else "-"}{abs(s)}%'; row=[]; d=OUT+'full clips/'; os.makedirs(d,exist_ok=True)
    f=lambda n:(np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/(.01*SR)))[:,None]
    L0=lambda t0,len_:slice(int(t0*SR/r),int(t0*SR/r)+int(len_*SR))
    for nm,y in V:
        T,C=timing(x,y,r,0,low,90 if nm[0]=='1' else 40); lag=int(np.median(T)*SR/1000)
        y=np.pad(y,((max(0,-lag),0),(0,0)))[max(0,lag):]
        c=y[L0(1,41/r)]*GAIN; T=T-np.median(T)
        assert len(c)==int(41/r*SR)
        log.append(f'{tag:18} {nm:20} lag {lag/44.1:6.1f} ms, {len(c)/SR:.1f} s, peak {abs(c).max():.3f}, rms {20*np.log10(c.std()):.2f} dB, attack {np.percentile(T,95)-np.percentile(T,5):.1f} ms match {C.mean():.3f} silent10ms {(np.abs(c[:len(c)//441*441]).reshape(-1,882).max(1)<1e-4).sum()}')
        sf.write(f'{d}{tag} - {nm}.wav',np.clip(c*f(len(c)),-1,1),SR,subtype='PCM_16')
        e=y[L0(SEC[t],12)]*GAIN; row+=[e*f(len(e)),np.zeros((int(.8*SR),2))]
    sf.write(f'{OUT}{tag} - stock, 2, 3, 4 in a row.wav',np.clip(np.concatenate(row[:-1]),-1,1),SR,subtype='PCM_16')
    if s>0: sf.write(f'{d}{NAME[t]} - original speed.wav',(x[SR:42*SR]*GAIN*f(41*SR)),SR,subtype='PCM_16')
    return log
if __name__=='__main__':
    with cf.ProcessPoolExecutor(3) as e:
        for l in e.map(job,[(t,s) for t in NAME for s in(6,-8)]): print('\n'.join(l))
