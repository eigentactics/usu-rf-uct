/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_feature.o .text.set_rx_sense. */
#include <stdint.h>

extern int32_t read_hw_noisefloor(void);

#define REG(addr) (*(volatile uint32_t *)(addr))

void set_rx_sense(uint32_t a0)
{
    int32_t nf = read_hw_noisefloor();
    int32_t sense = (int8_t)a0;
    int32_t half = (nf + 1) / 2;
    uint16_t lvl = (uint16_t)(sense * 2 - half);
    int16_t slvl = (int16_t)lvl;
    uint16_t thr = (uint16_t)((sense + 256) << 2);
    int16_t sthr = (int16_t)thr;
    uint8_t off = (sense == 0);
    uint8_t c = off | (slvl <= 32);
    uint8_t d;
    uint32_t v;

    v = REG(0x6001c01c) & 0xff00ffff;
    REG(0x6001c01c) = v | (c ? 0x00200000 : 0x00010000);

    v = REG(0x6001c010) & 0x007fffff;
    if (slvl <= 12 || off)
        v |= 0x06000000;
    else
        v |= (uint32_t)lvl << 23;
    REG(0x6001c010) = v;

    v = REG(0x6001c014) & 0x007fffff;
    if (slvl < 3 || off)
        v |= 0x01000000;
    else
        v |= (uint32_t)lvl << 23;
    REG(0x6001c014) = v;

    d = off | (sthr <= 0x2a8);
    v = REG(0x6001c0cc) & 0xfffffc00;
    v |= d ? 0x2a8 : (thr & 0x3ff);
    REG(0x6001c0cc) = v;

    if (sthr <= 0x28e || off) {
        v = (REG(0x6001c0cc) & 0xfff003ff) | 0x000a3800;
    } else {
        v = ((uint32_t)(thr & 0x3ff) << 10) | (REG(0x6001c0cc) & 0xfff003ff);
    }
    REG(0x6001c0cc) = v;

    v = REG(0x6001c0cc) & 0xc00fffff;
    v |= d ? 0x2a800000 : ((uint32_t)(thr & 0x3ff) << 20);
    REG(0x6001c0cc) = v;

    v = REG(0x6001c044) & 0xffffff00;
    if (slvl < -1 || off)
        v |= 254;
    else
        v |= lvl & 0xff;
    REG(0x6001c044) = v;

    if (c)
        REG(0x6001c124) = (REG(0x6001c124) & 0xff00ffff) | 0x00200000;
    else
        REG(0x6001c124) = ((uint32_t)(lvl & 0xff) << 16) | (REG(0x6001c124) & 0xff00ffff);
}
