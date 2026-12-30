/* planned <speed> in.raw out.raw : s16le stereo 44.1 kHz; prints every splice to stderr */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include "planned.h"
int main(int c, char **v)
{
    static Planned s; int16_t b[2*HOP]; if (c < 4) return 1;
    FILE *i = fopen(v[2], "rb"), *o = fopen(v[3], "wb"); if (!i || !o) return 1;
    planned_init(&s, (int)lrint((atof(v[1]) - 1) * 65536));
    for (int j = 0;;) {
        while (s.n < planned_need(&s)) { if (fread(b, 4, HOP, i) < HOP) goto end; planned_push(&s, b); }
        int at = s.o; planned_pull(&s, b); fwrite(b, 4, HOP, o);
        if (s.jumps != j) { j = s.jumps; fprintf(stderr, "%d %d %.4f %.4f\n", at, s.jump, s.ch / 16384., s.cl / 16384.); }
    }
end: fprintf(stderr, "# %u rows searched, %zu bytes of state, %d attacks\n", s.evals, sizeof s, s.non); fclose(o); return 0;
}
