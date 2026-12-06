/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_init.o .text.register_chipv7_phy_init_param. */
#include <stdint.h>
#include <string.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
extern uint8_t chip7_phy_init_ctrl[];
extern void pwr_limit_force(uint8_t *limits);

/* Copy the init-data blob at `addr` into phy_param / chip7_phy_init_ctrl, capping the
 * 14 per-rate target powers at the forced power limits. */
void register_chipv7_phy_init_param(uint32_t addr)
{
    const uint8_t *p = (const uint8_t *)addr;
    uint8_t lim[20];
    int i;

    memset(lim, 0, 20);
    lim[2] = 82;
    lim[3] = 82;
    lim[4] = 80;
    lim[7] = 72;
    lim[9] = 72;
    lim[10] = 72;
    lim[5] = 76;
    lim[6] = 76;
    lim[8] = 76;
    lim[11] = 70;
    lim[13] = 70;
    lim[14] = 70;
    lim[12] = 74;
    lim[15] = 68;

    PB[242] = p[0];
    PB[243] = p[1];
    pwr_limit_force(lim);

    for (i = 0; i < 14; i++) {
        uint8_t v = p[2 + i];
        uint8_t l = lim[2 + i];
        PB[244 + i] = v;
        if ((int32_t)l < (int32_t)(int8_t)v)
            PB[244 + i] = l;
    }
    PB[0x104] = p[18];

    for (i = 0; i < 14; i++)
        chip7_phy_init_ctrl[i] = p[19 + i];
    for (i = 0; i < 14; i++)
        chip7_phy_init_ctrl[14 + i] = p[33 + i];
    for (i = 0; i < 14; i++)
        chip7_phy_init_ctrl[28 + i] = p[47 + i];
    for (i = 0; i < 9; i++)
        PB[0x105 + i] = p[61 + i];

    *(uint16_t *)(PB + 0x118) = (uint16_t)(((uint32_t)p[70] << 8) | p[71]);
    PB[0x11a] = p[72];
    *(uint16_t *)(PB + 0x11c) = (uint16_t)(((uint32_t)(p[73] & 0x7f) << 8) | p[74]);
    PB[0x11e] = p[75];
    PB[0x11f] = p[76];
}
