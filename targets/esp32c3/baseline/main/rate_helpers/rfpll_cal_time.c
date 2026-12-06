/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

/* Use RV32 register-width types to preserve the callback results in a0. */
typedef uint32_t (*phy_read_fn)(uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t);
typedef uint32_t (*phy_write_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);

static uint32_t rfpll_read(uint32_t reg)
{
    phy_read_fn read = (phy_read_fn)g_phyFuns[110];
    return read(98, 1, reg, 7, 0);
}

static uint32_t rfpll_write_cap(uint32_t cap)
{
    phy_write_fn write = (phy_write_fn)g_phyFuns[111];
    return write(98, 1, 1, 7, 0, cap);
}

static void rfpll_collect(uint8_t samples[50])
{
    for (unsigned i = 0; i < 50; ++i)
        samples[i] = (uint8_t)rfpll_read(5);
}

static void rfpll_print_samples(const uint8_t samples[50])
{
    for (unsigned i = 0; i < 50; ++i)
        phy_printf("%d,", (int)samples[i]);
}

uint32_t rfpll_cal_time(uint32_t chan_freq, uint32_t calibrate)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6000e0c4u;
    volatile const uint32_t *const timer =
        (volatile const uint32_t *)(uintptr_t)0x60035000u;
    uint8_t samples[50];

    if (calibrate != 0) {
        *control = (*control & 0xffffff00u) | ((chan_freq << 1) & 0xffu);
        *control = (*control & 0xe7ffffffu) | 0x10000000u;
        *control = *control | 0x100u;
        ets_delay_us(2);

        while ((*control & 0x80000000u) == 0 &&
               (*control & 0x100u) != 0) {
        }

        *control = *control & ~0x100u;

        uint32_t start = *timer;
        rfpll_collect(samples);
        uint32_t end = *timer;

        phy_printf("chan_freq=%d: ", (int32_t)chan_freq);
        rfpll_print_samples(samples);
        return (uint32_t)phy_printf("%d\n", (int32_t)(end - start));
    }

    uint32_t saved_cap = rfpll_read(1);
    uint8_t cap = (uint8_t)(saved_cap - 5u);
    const uint8_t stop = (uint8_t)(saved_cap + 5u);

    do {
        rfpll_write_cap(cap);
        uint32_t start = *timer;
        rfpll_collect(samples);

        phy_read_fn read = (phy_read_fn)g_phyFuns[110];
        uint32_t end = *timer;
        uint32_t cap_readback = read(98, 1, 1, 7, 0);

        phy_printf("ir_cap_ext=%d: ", (int32_t)cap_readback);
        rfpll_print_samples(samples);
        cap = (uint8_t)(cap + 1u);
        phy_printf("%d\n", (int32_t)(end - start));
    } while (cap != stop);

    return rfpll_write_cap(saved_cap);
}
