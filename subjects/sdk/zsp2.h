/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef E7_ZSP2_H
#define E7_ZSP2_H
#include <stddef.h>
#include <stdint.h>

/* Freestanding reader. Input can be unaligned. The view borrows the buffer.
 * Expose only layouts actually implemented by the target runtime. */
typedef struct {
    uint16_t model;
    uint32_t parameter_bytes;
} zsp2_layout;

typedef struct {
    uint32_t id, header_crc, parameter_crc, parts;
    uint16_t model, names[4][12]; /* en, zh-CN, zh-TW, ja */
    uint8_t scene, style, options;
    const uint8_t *mask, *parameters;
    uint32_t size;
} zsp2_view;

static inline uint32_t zsp2_u32(const uint8_t *p) {
    return p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}

static inline uint32_t zsp2_crc(const uint8_t *p, size_t n) {
    uint32_t crc=UINT32_MAX;
    for (size_t i=0; i<n; ++i) {
        crc^=p[i];
        for (unsigned j=0; j<8; ++j)
            crc=(crc>>1)^((0u-(crc&1u))&UINT32_C(0xedb88320));
    }
    return ~crc;
}

/* pcnnp754-v1 only. Offsets in the packed coefficient stream. */
static inline int zsp2_padding754(const uint8_t *p) {
    unsigned bad=0;
    for (size_t group=0; group<40; group+=2) {
        for (size_t b=0; b<9; ++b) {
            size_t start=group*4640+b*512+(b ? 32 : 0);
            for (size_t r=0; r<16; ++r)
                for (size_t i=6; i<32; ++i) bad|=p[start+r*32+i];
        }
    }
    for (unsigned g=0; g<2; ++g) {
        size_t offset=g ? 1502208 : 978240;
        for (size_t i=20; i<32; ++i) bad|=p[offset+512+i];
        for (size_t b=0; b<(g ? 8u : 6u); ++b) {
            size_t start=offset+b*512+(b ? 32 : 0);
            for (size_t i=320; i<512; ++i) bad|=p[start+i];
        }
    }
    return !bad;
}

/* Validate on a worker, before handing any data to device-specific code.
 * Return 1 on success. On failure the caller's previous view is untouched. */
static inline int zsp2_read(const uint8_t *p, size_t n, const zsp2_layout *supported,
                            size_t count, zsp2_view *out) {
    if (!p || !out || !supported || n<256 || zsp2_u32(p)!=UINT32_C(0x3250535a) ||
        p[4]!=2 || p[5] || p[20]>3 || p[21]>3 || p[22]>15 || p[23]) return 0;
    zsp2_view v={0};
    v.model=(uint16_t)(p[6] | p[7]<<8);
    v.size=zsp2_u32(p+8);
    v.parameter_crc=zsp2_u32(p+12);
    v.id=zsp2_u32(p+16);
    v.header_crc=zsp2_u32(p+252);
    if (!v.size || (v.size&1) || n-256!=v.size || !v.parameter_crc || !v.id ||
        zsp2_crc(p,252)!=v.header_crc) return 0;
    size_t i=0;
    while (i<count && (supported[i].model!=v.model || supported[i].parameter_bytes!=v.size)) ++i;
    if (i==count) return 0;
    v.scene=p[20];
    v.style=p[21];
    v.options=p[22];
    v.parts=zsp2_u32(p+24);
    if (v.parts>>18) return 0;
    unsigned seen=0;
    for (unsigned k=0;k<6;k++) {
        unsigned source=(v.parts>>(3*k))&7u;
        if (!source) continue;
        if (source==7 || (seen&(1u<<source))) return 0;
        seen|=1u<<source;
    }
    for (unsigned l=0;l<4;l++) {
        int ended=0;
        for (unsigned k=0;k<12;k++) {
            const uint8_t *s=p+28+24*l+2*k;
            uint16_t c=(uint16_t)(s[0] | s[1]<<8);
            if (!c) ended=1;
            else if (ended || !((c>=32 && c<=126) || (c>=0x3041 && c<=0x30ff) ||
                                 (c>=0x4e00 && c<=0x9fff))) return 0;
            v.names[l][k]=c;
        }
        if (!v.names[l][0] || !ended) return 0;
    }
    v.mask=p+124;
    unsigned any=0, all=255;
    for (unsigned j=0;j<128;j++) { any|=v.mask[j]; all&=v.mask[j]; }
    if (!any || all==255) return 0;
    v.parameters=p+256;
    if (zsp2_crc(v.parameters,v.size)!=v.parameter_crc) return 0;
    int strict=v.model==754 && v.size==1506336;
    if (strict && !zsp2_padding754(v.parameters)) return 0;
    for (size_t j=1;j<v.size;j+=2) {
        unsigned hi=v.parameters[j]&127u;
        if (hi>=124u || (strict && hi<4u && (hi || v.parameters[j-1]))) return 0;
    }
    *out=v;
    return 1;
}
#endif
