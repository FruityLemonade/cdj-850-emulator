from c import *;from b import run
for c in CASES:
    x=load(c,'D').mean(1);o=run(x,SP[c]);print(c,np.round(o[::4],0))
