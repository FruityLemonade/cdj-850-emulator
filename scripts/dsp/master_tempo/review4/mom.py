from fin import *
# longest >3dB dips (file time) at given band
for t,m,vs,k in [('Stardust','tempo+6%','ABCDE',7),('Stardust','key_up2','ABCDE',7),('Stardust','key_down2','ABCDE',7),('Rainbow in the Sky','key_up2','ABCDE',7),('Rainbow in the Sky','key_down2','ABCDE',8),('Rainbow in the Sky','tempo-8%','ABCDE',8),('Rainbow in the Sky','tempo-8%','ABCDE',1),('Rainbow in the Sky','key_up2','ABCDE',0),('Equazion 4','key_down2','ABCDE',0),('Equazion 4','tempo+6%','ABCDE',1)]:
    R=envs(ref(t));print(t,m,fc[k],'Hz')
    for v in vs:
        Y=envs(out(t,m,v));s=SP[m];L=np.load(f'lag_{t}_{m}.npz')[f'{v}2'];md=np.nanmedian(L[1][L[2]>.8])/1000
        tt=np.arange(Y.shape[1])*88/SR;src=(tt*s+md)*SR/88;i=np.arange(R.shape[1])
        lo=np.interp(src,i,minimum_filter1d(R[k],15));act=lo>np.percentile(R[k],95)-15;act[:200]=0;act[-200:]=0
        d=np.where(act,lo-Y[k],0);q=np.convolve(np.clip(d-3,0,15),np.ones(25),'same');r=[]
        for _ in range(3):
            j=q.argmax();a=d[max(0,j-15):j+15]
            if q[j]>0:r.append((round(float(tt[j]*(1 if 'tempo' in m else s)),2),f'{a.max():.0f}dB {int((a>3).sum()*2)}ms'))
            q[max(0,j-300):j+300]=0
        print('  ',v,r)
