/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_rf[];
extern void **r_plf_funcs_p;

typedef uint32_t (*rf_tx_power_fn)(uint32_t, void *);
typedef uint32_t (*platform_base_fn)(uint32_t);

uint32_t r_lld_init_set_tx_power(void *index, uint32_t power)
{
    rf_tx_power_fn set_power;
    unsigned char *dst = (unsigned char *)&set_power;
    const unsigned char *src = rwip_rf + 28;

    for (unsigned int i = 0; i < sizeof set_power; ++i)
        dst[i] = src[i];

    uint16_t setting = (uint16_t)set_power(power, index);

    platform_base_fn get_base;
    dst = (unsigned char *)&get_base;
    src = (const unsigned char *)&r_plf_funcs_p[47];

    for (unsigned int i = 0; i < sizeof get_base; ++i)
        dst[i] = src[i];

    uint32_t base = get_base(UINT32_C(1024));
    uint32_t addr = base + UINT32_C(90) * (uint32_t)(uintptr_t)index
                         + UINT32_C(24);

    *(volatile uint16_t *)(uintptr_t)addr = setting;
    return base;
}
