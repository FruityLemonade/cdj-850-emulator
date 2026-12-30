import soundfile as sf,numpy as np,ast
SR=44100;K=ast.literal_eval(open('/tmp/w/key9.txt').read());A='/tmp/review9/audio/';O='/mnt/project-files/master-tempo-listening/round 7 voices, stereo fixed/'
def cut(f,a,b): c=sf.read(A+f)[0][int(a*SR):int(b*SR)]; n=len(c); return c*np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])/441)[:,None]
g=np.zeros((int(.7*SR),2))
def mk(name,L,a,b,k):
    r=[]
    for _ in range(k):
        for f in L: r+=[cut(f,a,b),g]
    y=np.concatenate(r[:-1]); sf.write(O+name,y,SR,subtype='PCM_16'); print(name,round(len(y)/SR,1),b-a)
w,c=K['without'],K['corrected']
mk('1 Voice, Rainbow up - original key, without, corrected, played twice.wav',['Rainbow in the Sky__reference_original.wav']+[f'Rainbow in the Sky__key_up2__{v}.wav' for v in(w,c)],3.5,7.5,2)
mk('2 Voice, Rainbow down - original key, without, corrected, played twice.wav',['Rainbow in the Sky__reference_original.wav']+[f'Rainbow in the Sky__key_down2__{v}.wav' for v in(w,c)],3.5,7.5,2)
mk('3 Side effect, Stardust down - without, corrected, 3 times.wav',[f'Stardust__key_down2__{v}.wav' for v in(w,c)],23.5,25.5,3)
