/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern int phy_printf(const char *, ...);
extern void txcal_debuge_mode(void);
extern void txcal_work_mode(void);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
extern void stop_tx_tone(uint32_t);
extern void ets_delay_us(uint32_t);
extern uint32_t get_power_db(uint32_t);

static uint32_t read_power_parameter(void)
{
    uint32_t value;
    __asm__ volatile ("lhu %0, 0(%1)"
                      : "=r"(value)
                      : "r"(phy_param + 828)
                      : "memory");
    return value;
}

uint32_t test_txtone_pwr(uint32_t tone, uint32_t count, uint32_t mode,
                        uint32_t tone_arg)
{
    uint32_t total = 0;
    int32_t samples = (int32_t)count;

    txcal_debuge_mode();

    if (mode == 0) {
        start_tx_tone_step(1, tone_arg, (uint8_t)tone, 0, 0, 0);
        for (int32_t i = 0; i < samples; ++i)
            total += get_power_db(read_power_parameter());
    } else if (mode == 1) {
        ets_delay_us(200);
        for (int32_t i = 0; i < samples; ++i) {
            start_tx_tone_step(1, tone_arg, (uint8_t)tone, 0, 0, 0);
            total += get_power_db(read_power_parameter());
            stop_tx_tone(1);
        }
        txcal_work_mode();
    }

    phy_printf("%d ", (int32_t)total);
    return total;
}
