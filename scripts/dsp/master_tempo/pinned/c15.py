v=lambda **k:dict(dict(how=('pv','fill'),fc=(350,),N=(4096,512),g=(10.,2.5),F=(8.,1.5),ov=8,sl=5.,steer=20.,lev=25.,th=(5,5,4),rel=(.08,.07,.04)),**k)
one=lambda **k:v(**dict(dict(how=('fill',),fc=(),g=(2.5,),F=(1.5,),lev=0.,allhi=True,Lm=28.,W=14.,sl=12.,pen=.004),**k))
C=dict(s12=one(sur=12.),s22=one(sur=22.),s22l=one(sur=22.,lam=.5),s22L=one(sur=22.,lam=1.5),W22=one(W=22.,sl=16.),h5=one(th=(6,5,5),rel=(.1,.07,.08)))
