exec(open('p1.py').read().split("# T in")[0])
# worst C softened mid attacks, using lag-corrected peak slope
for t,c in (('Equazion 4','key_up2'),('Stardust','key_down2')):
    s=CD[c];R=None
    for v in 'ABCDE':
        r,y=load(t,c,v);er=env(bp(r,300,8000),1);ey=env(bp(y,300,8000),1)
        d=er[6:]-er[:-6];p,_=S.find_peaks(d,height=d.max()*.35,distance=150);res=[]
        for q in p+3:
            i=int(q/s)
            if i<150 or i>len(ey)-150:continue
            z=ey[i-40:i+40];res.append((20*np.log10((z[6:]-z[:-6]).max()/d[q-3]),20*np.log10(z.max()/er[q-20:q+40].max()),round(i/1000*CD[c],2)))
        A_=np.array(res);w=A_[A_[:,0].argsort()][:4]
        print(t,c,v,'n',len(A_),'attack slope mean %.1f p10 %.1f peak %.1f'%(A_[:,0].mean(),np.percentile(A_[:,0],10),A_[:,1].mean()),'worst(file t):',[(float(a[2]),round(float(a[0]),1)) for a in w])
