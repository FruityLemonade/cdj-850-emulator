#include "voiceload.c"
#include <stdio.h>
#include <stdlib.h>
static S s; int main(int c,char**v){ FILE*i=fopen(v[2],"rb"),*o=fopen(v[3],"wb"); int16_t b[256]; planned_init(&s,(int)((atof(v[1])-1)*65536)); for(;;){ while(s.n<s.p/HOP+33){ if(fread(b,4,HOP,i)<HOP) goto e; planned_push(&s,b);} planned_pull(&s,b); fwrite(b,4,HOP,o);} e: fprintf(stderr,"peaks per frame %.0f\n",s.peaks/(s.o/512.*1.5)); return 0; }
