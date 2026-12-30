v=lambda **k:dict(dict(how=('pv','fill'),fc=(350,),N=(4096,512),g=(10.,2.5),F=(8.,1.5),ov=8,sl=5.,steer=20.,lev=25.,th=(5,5,4),rel=(.08,.07,.04)),**k)
one=lambda **k:v(**dict(dict(how=('fill',),fc=(),g=(2.5,),F=(1.5,),lev=0.,allhi=True,Lm=28.,W=14.,sl=12.,pen=.004),**k))
C=dict(k5lo3=v(slo=3.),k5lo6=v(slo=6.),k5h=v(slo=6.,g=(6.,2.5),F=(5.,1.5)),one=one(),one2=one(sl=20.,g=(5.,),F=(4.,)))
