from lag import *
import os
if __name__=='__main__':
    J=[(t,m) for t in T for m in M if not os.path.exists(f'lag_{t}_{m}.npz')]
    with ProcessPoolExecutor(2) as p: list(p.map(job,J))
