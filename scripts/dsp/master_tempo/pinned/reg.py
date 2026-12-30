from mix import *; from ev import load
def raw(m,k=KB):
    return [detect(m,None,160,12,k['th'][0],k['rel'][0]),detect(m,250,2500,8,k['th'][1],k['rel'][1]),detect(m,2500,None,6,k['th'][2],k['rel'][2])]
if __name__=='__main__':
    for t in('equazion','energize','stardust','rainbow'):
        x=load(f'/tmp/w/in_{t}.raw'); m=x.sum(1)/2; D=raw(m); print(t,round(len(m)/SR))
        for a in range(0,44,4): print(f'  {a:2}s',' | '.join(' '.join('%.0f'%v for q,v in d if a*SR<=q<(a+4)*SR) for d in D))
