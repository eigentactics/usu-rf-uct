/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_basic.o .text.ram_set_chan_cal_interp. */
#include <stdint.h>

/* Linear interpolation of a per-channel calibration byte from three signed anchor points
 * (channels 1, 6 and 11); channels past 11 use the third anchor plus 2. */
uint32_t ram_set_chan_cal_interp(uint32_t a0, uint32_t a1)
{
    const uint8_t *tab = (const uint8_t *)a0;
    uint8_t c = (uint8_t)(a1 - 1);

    if (c < 6) {
        int32_t lo = (int8_t)tab[0];
        int32_t hi = (int8_t)tab[1];
        return (uint8_t)((hi - lo) * (int32_t)c / 5 + lo);
    } else {
        uint8_t t2 = tab[2];
        uint8_t r = (uint8_t)(t2 + 2);
        if (c > 10)
            return r;
        uint8_t t1 = tab[1];
        int32_t d = (int32_t)(int8_t)t2 - (int32_t)(int8_t)t1;
        return (uint8_t)(d * ((int32_t)c - 5) / 5 + t1);
    }
}
