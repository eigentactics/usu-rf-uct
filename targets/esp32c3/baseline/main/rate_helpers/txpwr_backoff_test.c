/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void chip_v7_set_chan(int8_t channel, uint8_t secondary);
extern void txcal_debuge_mode(void);
extern void txcal_work_mode(void);
extern int32_t tx_pwr_backoff(uint8_t *params, uint8_t *status,
                              int8_t power, uint8_t mode);
extern int phy_printf(const char *, ...);

static int8_t backoff_power(void)
{
    uint32_t low = ((uint32_t)phy_param[368] + 40u) & 0xffu;
    return (int8_t)((int32_t)(low ^ 0x80u) - 0x80);
}

uint32_t txpwr_backoff_test(void)
{
    uint8_t status;
    uint8_t result[3];

    for (unsigned i = 0; i < 3; ++i) {
        chip_v7_set_chan((int8_t)(1 + 5 * i), 0);
        txcal_debuge_mode();

        int32_t first = tx_pwr_backoff(phy_param + 0xf4, &status,
                                       backoff_power(), 0);
        int32_t value = 0;
        if (first != 0 || status != 1) {
            int32_t second = tx_pwr_backoff(phy_param + 0xf4, &status,
                                            backoff_power(), 0);
            if (second != 0 || status != 1) {
                uint32_t low = ((uint32_t)first + (uint32_t)second) & 0xffffu;
                int32_t sum = (int32_t)(low ^ 0x8000u) - 0x8000;
                value = (sum + 1) / 2;
            }
        }

        result[i] = (uint8_t)value;
        txcal_work_mode();
    }

    return (uint32_t)phy_printf("tx_backoff: %d, %d, %d\n",
                                result[0], result[1], result[2]);
}
