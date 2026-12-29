"""Finalists. Needs ts.py, new.py, heal.py beside it. f(x stereo float, rate) -> stereo float."""
import numpy as np, new, heal
_P1=dict(al=.0002,cj=.3,be=.015,Lmax=29.,wt=(4.,1.5,.8),W0=14,jl=20.,K=30,cL=.01)
_P2=dict(al=.0002,cj=.3,be=.02,Lmax=29.,wt=(3.,1.5,.8),W0=12,jl=20.,K=16)
def cand1(x,rate):
    """planned splicing, time domain only"""
    new._C.clear(); y=new.stretch(np.asarray(x,float),rate,**_P1); new._C.clear(); return y
def cand2(x,rate):
    """same planner; splices below ~1 kHz are joined in the spectrum with matched phases"""
    new._C.clear(); y=heal.heal(np.asarray(x,float),rate,N=2048,skw=_P2,fsplit=1000,rad=.95,dec=20.,klow=0,hold=.7,guard=True); new._C.clear(); return y
