/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rx_2440_opt_en;
extern uint32_t rx_2440_opt_time;
extern uint8_t rx_2440_print_en;
extern void **g_phyFuns;

extern void phy_set_freq(uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern void start_tx_tone_step(int, int, int, int, int, int);
extern void freq_offset_get_pwr(int, int, uint64_t *, uint16_t *, int, int);
extern int phy_printf(const char *, ...);

typedef void (*phy_reg_write_fn)(uint8_t, uint8_t, uint8_t,
                                 uint8_t, uint8_t, uint8_t);

static void rx_2440_write_dreg(uint8_t reg, uint8_t value)
{
    phy_reg_write_fn write_reg = (phy_reg_write_fn)g_phyFuns[111];
    write_reg(109, 0, reg, 4, 0, value);
}

uint32_t rx_2440m_opt(void)
{
    uint8_t selected[2] = {23, 23};

    if (rx_2440_opt_en != 0) {
        volatile uint32_t *const timer =
            (volatile uint32_t *)(uintptr_t)0x60035000u;
        volatile uint32_t *const control =
            (volatile uint32_t *)(uintptr_t)0x6001c02cu;
        uint64_t measurement[8];
        uint16_t offset;
        uint64_t power[6];

        rx_2440_opt_time = *timer;
        phy_set_freq(2444, 0);

        *control = (*control & 0x00ffffffu) | 0x4b000000u;
        *control |= 0x00800000u;

        for (int pass = 0; pass < 2; ++pass) {
            const uint8_t reg = pass == 0 ? 4 : 6;
            uint64_t best = 0;

            for (int i = 0; i < 6; ++i) {
                const uint8_t dreg = (uint8_t)(21 + i);
                uint64_t sum = 0;

                rx_2440_write_dreg(reg, dreg);
                ets_delay_us(10);

                for (int repeat = 0; repeat < 2; ++repeat) {
                    start_tx_tone_step(1, -103, 0, 0, 0, 0);
                    freq_offset_get_pwr(6, 10, measurement, &offset, 0, 0);
                    const uint64_t first = measurement[0];

                    start_tx_tone_step(1, -102, 0, 0, 0, 0);
                    freq_offset_get_pwr(6, 10, measurement, &offset, 0, 0);
                    sum += first + measurement[0];
                }

                power[i] = sum >> 19;
                if (i == 0 || power[i] < best) {
                    best = power[i];
                    selected[pass] = dreg;
                }
            }

            rx_2440_write_dreg(reg, selected[pass]);

            if (rx_2440_print_en != 0) {
                for (int i = 0; i < 6; ++i) {
                    phy_printf("%d, dreg=%d, sig_pwr=%lld\n",
                               pass, 21 + i, (long long)power[i]);
                }
                phy_printf("%d, dreg=%d, sig_pwr=%lld\n",
                           pass, (int)selected[pass], (long long)best);
            }
        }

        *control = (*control & 0x00ffffffu) | 0x32000000u;
        *control |= 0x00800000u;
        *control &= 0xff7fffffu;
    }

    return (uint32_t)phy_printf("rtc_dreg=%d, dig_dreg=%d\n",
                                (int)selected[0], (int)selected[1]);
}
