/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#include <string.h>

extern void ets_delay_us(uint32_t);
extern uint32_t rw_le_v9_testmode_tx(uint32_t, uint32_t, uint32_t,
                                    uint32_t, uint32_t, uint32_t,
                                    uint32_t);
extern uint32_t GetStopCmd(void);
extern int phy_printf(const char *, ...);

static const uint32_t hop_sequence[40] = {
    23, 30, 35,  4, 18, 19, 11, 36, 22, 31,
    25, 12,  7, 32, 17, 39, 14,  1, 37,  5,
    20,  8, 26,  2, 21, 33, 13, 27,  0, 34,
     9, 28,  3,  6, 15, 10, 16, 24, 29, 38
};

static void pulse_tx_control(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60026018);

    *reg |= UINT32_C(0x200);
    ets_delay_us(1);
    *reg &= ~UINT32_C(0x200);
    ets_delay_us(1);
}

uint32_t fcc_le_v9_tx_hoope(uint32_t arg0, uint32_t unused,
                            uint32_t arg2, uint32_t arg3,
                            uint32_t arg4, uint32_t limit)
{
    uint32_t channels[40];
    uint32_t index = 0;
    uint32_t count = 0;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;

    (void)unused;
    copy(channels, hop_sequence, sizeof channels);

    do {
        pulse_tx_control();
        ++count;

        uint32_t status = rw_le_v9_testmode_tx(
            arg0, channels[index], arg2, arg3, UINT32_C(0x71764129),
            arg4, 1);

        if (++index == 40)
            index = 0;

        if (status != 0 || GetStopCmd() == 0)
            break;
    } while (limit == 0 || count < limit);

    pulse_tx_control();
    return (uint32_t)phy_printf("TX done!\n");   
}
