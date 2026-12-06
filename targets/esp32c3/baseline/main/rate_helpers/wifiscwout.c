/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t short_log_en;
extern int phy_printf(const char *, ...);
extern void rftest_set_chan(uint8_t, uint8_t);
extern void txcal_debuge_mode(void);
extern uint32_t txcal_work_mode(void);
extern uint32_t start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, uint32_t);

uint32_t wifiscwout(void *arg)
{
    const volatile unsigned char *bytes = arg;
    const volatile uint32_t *words = arg;
    uint32_t power = words[2];

    if (words[0] == 0) {
        phy_printf(" wifi single carrier tx stop\n");
        start_tx_tone_step(0, 0, 0, 0, 0, 0);
        return txcal_work_mode();
    }

    uint8_t short_log = short_log_en;
    int channel = (int32_t)words[1];
    int whole = (int32_t)power >> 2;
    int fractional = (int)(power & 3u) * 25;

    if (short_log != 0) {
        phy_printf("wifi single carrier tx start: chan=%d, pwr=20-%d.%d\n",
                   channel, whole, fractional);
    } else {
        phy_printf(" wifi single carrier tx out, single carrier is in %d channel,"
                   " power is about (20-%d.%d)dBm\n",
                   channel, whole, fractional);
    }

    rftest_set_chan(bytes[4], 0);
    txcal_debuge_mode();

    uint32_t reg = *(const volatile uint32_t *)(uintptr_t)0x60006004u;
    uint32_t step = (words[2] - reg + 40u) & 0xffu;
    if (step >= 128u)
        step = 0;

    return start_tx_tone_step(1, 0, step, 0, 0, 0);
}
