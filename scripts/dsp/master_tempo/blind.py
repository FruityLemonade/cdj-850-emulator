import soundfile as sf,numpy as np,secrets,glob,os,shutil
O='/mnt/project-files/master-tempo-listening/'; D='/tmp/review/audio/'; os.makedirs(D)
let=list('ABCD'); secrets.SystemRandom().shuffle(let); open('/tmp/w/key.txt','w').write(' '.join(f'{i+1}={l}' for i,l in enumerate(let)))
SR=44100; sec=dict(zip(('Equazion 4','Energize','Stardust'),(27,14,27)))
for t in sec:
    x,_=sf.read(f'{O}full clips/{t} - original speed.wav'); sf.write(f'{D}{t}__reference_original.wav',x,SR,subtype='PCM_16')
    a=(sec[t]-1)*SR; sf.write(f'{D}{t}__reference_original_keyshift_section.wav',x[a:a+12*SR],SR,subtype='PCM_16')
    for s in('+6%','-8%'):
        for i,n in enumerate(('1 stock','2 waveform matching','3 phase vocoder','4 combined')):
            y,_=sf.read(f'{O}full clips/{t} {s} - {n}.wav'); sf.write(f'{D}{t}__tempo{s}__{let[i]}.wav',y,SR,subtype='PCM_16')
    for s in('up','down'):
        y,_=sf.read(f'{O}key shift/{t} {s} 2 semitones - stock, 2, 3, 4 in a row.wav')
        for i in range(4):
            b=int(i*12.8*SR); sf.write(f'{D}{t}__key_{s}2__{let[i]}.wav',y[b:b+12*SR],SR,subtype='PCM_16')
