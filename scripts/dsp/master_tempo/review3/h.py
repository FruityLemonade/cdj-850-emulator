# per-event view: harmonics-to-noise inside voice (comb), burst rate and splice-local disturbance; event list
from c import *;import pickle
t,V,PAD,PER,R=pickle.load(open('r.pkl','rb'));G=pickle.load(open('g.pkl','rb'))
from scipy.ndimage import median_filter
print('bursts: voice frames where pitch dev>15c mean of partials: % time, events/s; valley-fill mean / % time >+8dB ; at-splice vs away: cents, valley; mid-low band splice asynchrony; steady vibr: src-time list of worst')
for k,r in R.items():
    if k[0]=='ctl':continue
    c=r['cents_abs'];v=r['valley'];b=(c>6)&V;ev=(np.diff(b.astype(int))==1).sum()/(V.sum()*.005)
    T,L,_=G[k][1];d=np.abs(np.diff(L));j=T[1:][d>.004];near=np.zeros(len(t),bool)
    for q in j:near|=abs(t-q)<.03
    TL,LL,_=G[k][0]
    asy=np.nanpercentile(abs(LL-L)*1000,[50,90]);asH=np.nanpercentile(abs(G[k][2][1]-L)*1000,[50,90])
    # sizes of splice jumps distribution
    js=np.diff(L)[d>.004]*1000
    mm=S.convolve(c*V,np.ones(20)/20,'same');idx=[];z=mm.copy()
    for _ in range(5):i=z.argmax();idx.append('%.2f(%.0f)'%(t[i]/(SP[k[0]] if 'tempo' in k[0] else 1),z[i]));z[max(0,i-80):i+80]=0
    print('%-9s %s '%k,'bad %.1f%% %.2f/s |valley med %.1f, >8dB %.0f%% |splice %.1f away %.1f cents; valley %.1f/%.1f |low-mid ms %.1f %.1f hi-mid %.1f %.1f| jump p10-90 %.0f..%.0f n%d'%(100*b.sum()/V.sum(),ev,np.median(v[V]),100*(v[V]>8).mean(),c[near&V].mean(),c[~near&V].mean(),v[near&V].mean(),v[~near&V].mean(),*asy,*asH,*np.percentile(js,[10,90]),len(js)),idx)
