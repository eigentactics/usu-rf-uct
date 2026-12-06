/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern uint8_t ble_2_rf_chan_tab[40];
extern void **r_ip_funcs_p;

typedef uint16_t cca_u16 __attribute__((__may_alias__));
typedef uint32_t cca_u32 __attribute__((__may_alias__));

typedef uint32_t (*cca_clock_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*cca_control_fn)(uint32_t);
typedef uint32_t (*cca_report_fn)(volatile uint8_t *);

static inline volatile uint8_t *cca_env(void)
{
    return (volatile uint8_t *)(uintptr_t)*(volatile uint32_t *)&p_lld_cca;
}

static inline void *cca_hook(unsigned slot)
{
    void **table = *(void **volatile *)&r_ip_funcs_p;
    return ((void *volatile *)table)[slot];
}

uint32_t r_lld_cca_sw_handle(uint32_t sample, uint32_t rf_channel,
                             uint32_t inhibit)
{
    volatile uint8_t *env = cca_env();
    uint8_t channel = env[8];

    if ((uint32_t)ble_2_rf_chan_tab[channel] != rf_channel)
        return sample;

    uint32_t result = ((cca_clock_fn)cca_hook(153))(sample, rf_channel, inhibit);

    env = cca_env();
    channel = env[8];
    uint32_t base = *(volatile cca_u32 *)(env + 40);
    volatile uint8_t *entry =
        (volatile uint8_t *)(uintptr_t)(base + 12u * channel);
    uint32_t timestamp = *(volatile cca_u32 *)(entry + 4);

    if (((result - timestamp) & UINT32_C(0x0fffffff)) <=
            UINT32_C(0x07fffffe) || inhibit != 0)
        return result;

    entry[1] = (uint8_t)sample;
    uint16_t flags = *(volatile cca_u16 *)(env + 4);
    int32_t threshold = *(volatile int8_t *)(env + 7);
    int above = (int32_t)sample > threshold;

    if (flags & 16u) {
        result = ((cca_control_fn)cca_hook(613))((uint32_t)above);
        uint8_t state = entry[0];
        entry[0] = (uint8_t)(above ? (state | 8u) : (state & 0xf5u));
        return result;
    }

    if (above) {
        result = ((cca_control_fn)cca_hook(607))((uint32_t)-120);
        entry[0] = (uint8_t)(entry[0] | 32u);
        entry[8] = (uint8_t)(entry[8] + 1u);

        env = cca_env();
        if (*(volatile cca_u16 *)(env + 4) & 4u)
            return ((cca_report_fn)cca_hook(616))(entry);

        return result;
    }

    uint8_t state = entry[0];
    entry[8] = 0;
    entry[0] = (uint8_t)(state & 0xdfu);
    return result;
}
