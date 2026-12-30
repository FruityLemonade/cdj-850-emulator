from c import *;import pickle
from scipy.ndimage import maximum_filter1d
t0,V0,PAD0,PER,R=pickle.load(open('r.pkl','rb'))
def hp(d,k=81):
    w=np.ones(k)/k;return d-S.fftconvolve(d,w[:,None],'same',axes=0)/S.fftconvolve(np.ones_like(d),w[:,None],'same',axes=0)
n=4096;f=np.fft.rfftfreq(n,1/sr);s=(f>200)&(f<4000)
for nm,M in(('PAD',PAD0),('VOICE',V0&(t0<13.5))):
    t=t0[M];a=20*np.log10(abs(stft_at(ref.mean(1),t*sr,n))+1e-7)
    pk=(a==maximum_filter1d(a,11,axis=1))&s;rel=a-a[:,s].max(1)[:,None]
    for c in CASES[2:]+CASES[:1]:
        for l in 'ABCDE':
            b=20*np.log10(abs(stft_at(load(c,l).mean(1),(t+np.polyval(R[c,l]['map'],t))/SP[c]*sr,n))+1e-7)
            D=hp(b-a);o=[]
            for lo,hi in((-12,1),(-24,-12),(-36,-24)):
                q=pk&(rel>lo)&(rel<=hi);o.append('%.2f/%.1f'%(np.sqrt((D[q]**2).mean()),np.percentile(abs(D[q]),95)))
            q=pk&(rel>-20);fr=np.sqrt((D**2*q).sum(1)/q.sum(1));bad=fr>2.5;ev=(np.diff(bad.astype(int))==1).sum()/(len(t)*.005)
            print(nm,c,l,'partial wobble dB rms/p95 strong,mid,weak',o,'>2.5dB: %.0f%% %.1f/s'%(100*bad.mean(),ev))
