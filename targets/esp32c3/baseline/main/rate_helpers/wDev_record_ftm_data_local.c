/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* These declarations reflect the register arguments and results at the
   RV32 call sites, including the two-word T3 result in a0:a1. */
extern void ets_delay_us(uint32_t);
extern uint64_t hal_mac_ftm_get_t3(void *);
extern void wDev_ftm_record_t2t3(void *, uint32_t, uint64_t, uint64_t,
                                int32_t, uint32_t);

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

void wDev_record_ftm_data_local(void *rx_info, void *frame)
{
    const unsigned char *rx = rx_info;
    unsigned char *f = frame;

    ets_delay_us(50);
    uint64_t t3 = hal_mac_ftm_get_t3(rx_info);

    if ((f[1] & 0x48u) != 0 || f[24] != 4u || f[25] != 33u)
        return;

    uint32_t fine = (load_le32(rx + 28) >> 20) & 0x7ffu;
    if (fine > 1023u)
        fine = 2048u - fine;

    uint64_t t2 = (uint64_t)load_le32(rx + 12) * 640u
                - UINT64_C(0x3400)
                + (uint32_t)(rx[11] & 0x7fu) * 8u
                + fine;

    uint32_t token = f[26];
    int32_t rssi = rx[0];
    if (rssi >= 128)
        rssi -= 256;

    wDev_ftm_record_t2t3(f + 10, token, t2, t3, rssi, 0);
}
