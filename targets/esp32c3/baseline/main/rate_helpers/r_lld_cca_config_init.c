/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern uint32_t p_lld_cca;
extern void *sdk_cfg_priv_opts;

typedef void *(*cca_platform_fn)(void *, uint32_t, uint32_t, uint32_t,
                                 void *);

static inline void cca_store16(uintptr_t address, uint16_t value)
{
    __asm__ volatile ("sh %0, 0(%1)"
                      :
                      : "r" ((uint32_t)value), "r" (address)
                      : "memory");
}

static uint16_t cca_interval(uint32_t value)
{
    uint32_t product = value * UINT32_C(1000);
    return (uint16_t)((int32_t)product / INT32_C(625));
}

uint32_t r_lld_cca_config_init(void *config, uint32_t threshold,
                               uint32_t option, uint32_t interval,
                               void *secondary_interval)
{
    cca_platform_fn platform_init = (cca_platform_fn)r_plf_funcs_p[60];
    void *result = platform_init(config, threshold, option, interval,
                                 secondary_interval);

    if (((const volatile uint8_t *)result)[25] != 2)
        return (uint32_t)(uintptr_t)result;

    uintptr_t state = (uintptr_t)p_lld_cca;
    uint32_t flags = (uint32_t)(uintptr_t)config;

    cca_store16(state + 4, (uint16_t)flags);
    *(volatile uint8_t *)(state + 7) = (uint8_t)(UINT32_C(0) - threshold);
    if (option != 0)
        *(volatile uint8_t *)(state + 26) = (uint8_t)option;

    uint32_t mode = flags >> 12;
    uint16_t duration = interval != 0
        ? cca_interval(interval)
        : ((flags & 16u) != 0 && mode != 4u ? 96u : 64u);
    cca_store16(state + 16, duration);

    if (secondary_interval != 0)
        cca_store16(state + 18,
                    cca_interval((uint32_t)(uintptr_t)secondary_interval));

    if ((flags & 4u) != 0)
        cca_store16((uintptr_t)&sdk_cfg_priv_opts + 16u, 400u);

    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x60011084u;
    uint32_t value = *reg;
    *reg = mode == 4u ? (value | UINT32_C(2)) : (value & ~UINT32_C(2));

    return (uint32_t)(uintptr_t)result;
}
