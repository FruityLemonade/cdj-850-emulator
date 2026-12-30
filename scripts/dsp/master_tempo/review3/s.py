import pickle,numpy as np
t,V,PAD,PER,R=pickle.load(open('r.pkl','rb'));V2,PD2,PR2=V[::2],PAD[::2],PER[::2]
print('case        lsd512 2048 8192|percLSD512|cents mean,p95 bias| valley|warbV p95 |warbPad|warbLow|pulseCorr depth%|rough d|bass V per|stereo sd|HFpeak drop, floor')
for (c,l),r in R.items():
    q=lambda k,M=V:r[k][M]
    hr,hx=r['hf_ref'][PER],r['hf'][PER];pk=hr>np.percentile(hr,95);fl=hr<np.percentile(hr,30)
    print(('%-9s %-5s'%(c,l)),'%.2f %.2f %.2f|%.2f|'%(*[q('lsd%d'%n,V2).mean() for n in(512,2048,8192)],r['lsd512'][PR2].mean()),'%.1f %.1f %+.1f|'%(q('cents_abs').mean(),np.percentile(q('cents_abs'),95),np.median(q('cents_med'))),'%+.2f|'%q('valley').mean(),'%.2f %.2f|%.2f|%.2f|'%(q('warble').mean(),np.percentile(q('warble'),95),q('warble',PAD).mean(),q('warbleLow').mean()),'%.2f %.0f|'%(np.corrcoef(q('pulse'),q('pulse_ref'))[0,1],100*q('pulse').mean()/q('pulse_ref').mean()),'%+.1f%%|'%(100*(q('rough').mean()/q('rough_ref').mean()-1)),'%.2f %.2f|'%(q('bassdev').mean(),q('bassdev',PER).mean()),'%.2f|'%r['stereo'].std(),'%.1f %+.1f'%((hx-hr)[pk].mean(),(hx-hr)[fl].mean()))
