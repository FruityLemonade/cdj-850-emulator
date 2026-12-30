import soundfile as sf,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p
x,sr=sf.read('/tmp/review4/audio/Rainbow in the Sky__reference_original.wav');m=x.mean(1)
f,a=p.subplots(4,1,figsize=(20,22))
for i in range(4):
    a[i].specgram(m[int(i*10.25*sr):int((i+1)*10.25*sr)],4096,sr,noverlap=3500,vmin=-130,vmax=-40,xextent=(i*10.25,i*10.25+10.25));a[i].set_ylim(0,5000)
p.tight_layout();p.savefig('/tmp/review4/work/ref.png',dpi=60)
