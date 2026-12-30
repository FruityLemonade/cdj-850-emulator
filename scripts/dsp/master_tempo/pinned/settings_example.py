v=lambda **k:dict(dict(how=('pv','fill'),fc=(350,),N=(4096,512),g=(10.,2.5),F=(8.,1.5),ov=8,sl=5.,steer=20.),**k)
C=dict(slim=None,s20=v(),lev25=v(lev=25.),lev50=v(lev=50.),th4=v(lev=25.,th=(6,5,4),rel=(.1,.07,.05)),th3=v(lev=25.,th=(5,4,3),rel=(.08,.05,.03)),Lm25=v(lev=25.,Lm=26.))
