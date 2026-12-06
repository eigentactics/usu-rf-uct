/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_analog_cal.o .text.rc_cal. */
#include <stdint.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
#define RC_CAL_DONE 0x00800000u

extern uint32_t get_rc_dout(uint32_t mode);

static inline uint8_t rc_clamp(int16_t v)
{
    if (v > 63)
        v = 63;
    else if (v < 2)
        v = 2;
    return (uint8_t)v;
}

/* One-shot RC calibration: measure the RC dout and derive eight filter codes, each scaled
 * from (dout + 56) * 82 by a per-filter divisor, offset by -8 and clamped to [2, 63]. */
void rc_cal(void)
{
    uint32_t done = phy_param[0x120 / 4] & RC_CAL_DONE;
    int32_t d8, d7, x;
    int16_t v[4], w[4];
    uint32_t dout;
    double d;
    int i;

    if (done)
        return;

    d8 = PB[0x2a5] == 0 ? 190 : 155;
    d7 = PB[0x2a5] == 0 ? 0x19a : 0x163;
    dout = get_rc_dout(PB[243]);
    PB[0x166] = (uint8_t)dout;
    x = (int32_t)((dout + 56) * 82);

    v[0] = (int16_t)(x / 190 - 8);
    v[2] = (int16_t)(x / 410 - 8);
    v[3] = (int16_t)(x / d7 - 8);
    v[1] = (int16_t)(x / d8 - 8);
    for (i = 0; i < 4; i++)
        PB[0x167 + i] = rc_clamp(v[i]);

    d = (double)x;
    w[0] = (int16_t)(int32_t)(d / 260.0 - 8.0);
    w[1] = (int16_t)(x / 312 - 8);
    w[2] = (int16_t)(int32_t)(d / 197.6 - 8.0);
    w[3] = w[1];
    for (i = 0; i < 4; i++)
        PB[0x16b + i] = rc_clamp(w[i]);

    phy_param[0x120 / 4] |= RC_CAL_DONE;
}
