#include <stdio.h>
#ifdef SHOW
#define DBG(a,e,v,f) if(v>=0)fprintf(stderr,"SEC %.2f %.2f %d\n",(a)/44100.,(e)/44100.,v)
#endif
#include "engine.c"
#include <stdio.h>
#include <stdlib.h>
static S s; int main(int c,char**v){ FILE*i=fopen(v[2],"rb"),*o=fopen(v[3],"wb"); int16_t b[256]; int k,eof=0; planned_init(&s,(int)((atof(v[1])-1)*65536)); for(;;){ while(s.n<s.p/HOP+33){ k=fread(b,4,HOP,i); if(k<HOP){ for(int j=2*k;j<256;j++)b[j]=0; eof++; } planned_push(&s,b);} if(eof*HOP>s.p-(s.p-AHEAD)+4224) break; planned_pull(&s,b); fwrite(b,4,HOP,o); }
 double sec=s.o/44100.; fprintf(stderr,"%.1f s, %d pins, %.1f joins/s, %d late, search %.2f M/s, voice restarts %d, consonants %d; voice passages:",sec,s.np,s.joins/sec,s.late,s.work/sec/1e6,s.nR,s.nC);
 int p=0; for(int j=s.np>255?s.np-255:0;j<s.np;j++){ Pin*q=&s.pin[j&255]; if(q->voice!=p) fprintf(stderr,p?"-%.1f":" %.1f",q->t/44100.); p=q->voice; } fprintf(stderr,"\n"); if(c>4){ for(int j=s.np>255?s.np-255:0;j<s.np;j++) printf("%d %d %d\n",s.pin[j&255].t,s.pin[j&255].fl,s.pin[j&255].voice);} return 0; }
