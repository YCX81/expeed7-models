// SPDX-License-Identifier: GPL-3.0-only
#include "zsp2.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static void crc(uint8_t *dst, const uint8_t *p, size_t n) {
    uint32_t x=zsp2_crc(p,n);
    for (unsigned i=0; i<4; i++) dst[i]=(uint8_t)(x>>(8*i));
}
int main(int argc, char **argv) {
    assert(argc==2);
    const zsp2_layout ok[]={{754,1506336}}, other[]={{740,1137056}};
    const size_t n=256+ok[0].parameter_bytes;
    FILE *f=fopen(argv[1],"rb");
    assert(f);
    uint8_t *s=malloc(n+1);
    assert(s);
    uint8_t *p=s+1; /* intentionally unaligned */
    assert(fread(p,1,n,f)==n && fgetc(f)==EOF && !ferror(f));
    fclose(f);
    zsp2_view v;
    assert(zsp2_read(p,n,ok,1,&v));
    assert(v.model==754 && v.parameters==p+256 && v.mask==p+124);
    uint32_t original=v.parameter_crc;
    assert(!zsp2_read(p,n,other,1,&v));
    assert(!zsp2_read(p,255,ok,1,&v));
    assert(!zsp2_read(p,n-1,ok,1,&v));
    assert(!zsp2_read(p,n+1,ok,1,&v));
    p[22]^=1;
    assert(!zsp2_read(p,n,ok,1,&v));
    p[22]^=1;
    p[n-1]^=1;
    assert(!zsp2_read(p,n,ok,1,&v));
    p[n-1]^=1;
    /* Rebuild both checksums so each rejection exercises the numerical rules. */
    const size_t loc[]={6,978240+320,1502208+512+20,1506334,0,0};
    const uint16_t bad[]={0x3c00,0x8000,0x0400,0x3c00,1,0x7c00};
    for (unsigned k=0;k<sizeof(loc)/sizeof(loc[0]);k++) {
        uint8_t *x=p+256+loc[k], a=x[0], b=x[1];
        x[0]=(uint8_t)bad[k]; x[1]=(uint8_t)(bad[k]>>8);
        crc(p+12,p+256,n-256);
        crc(p+252,p,252);
        assert(!zsp2_read(p,n,ok,1,&v) && v.parameter_crc==original);
        x[0]=a; x[1]=b;
    }
    free(s);
    puts("PASS reader: unaligned input, layout, size, CRC, padding, FP16, unchanged output");
}
