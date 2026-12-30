v=lambda **k:dict(dict(how=('pv','fill'),fc=(350,),N=(4096,512),g=(10.,2.5),F=(8.,1.5),ov=8,sl=5.,steer=20.,lev=25.,th=(6,5,4),rel=(.1,.07,.04)),**k)
C=dict(h4=v(),lo3=v(slo=3.),lo6=v(slo=6.),lo12=v(slo=12.),k5=v(slo=6.,th=(5,5,4),rel=(.08,.07,.04)),N2=v(slo=6.,N=(2048,512)))
