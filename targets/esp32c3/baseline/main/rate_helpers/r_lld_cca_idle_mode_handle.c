/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_plf_funcs_p;

uint32_t r_lld_cca_idle_mode_handle(uint32_t arg)
{
    if (arg != 0)
        return arg;

    uintptr_t env = (uintptr_t)p_lld_cca;
    uint16_t limit = *(const volatile uint16_t *)(env + 14u);
    uint16_t current = *(const volatile uint16_t *)(env + 16u);

    if (current >= limit)
        return 0;

    unsigned mode = *(const volatile uint16_t *)(env + 4u) >> 12;
    uint8_t index;
    uint16_t value;

    if (mode == 1u) {
        index = *(const volatile uint8_t *)(env + 13u);
        uint16_t offset = *(const volatile uint16_t *)(env + 20u);
        value = (uint16_t)((int32_t)current - (int32_t)offset);
    } else if (mode == 2u) {
        uint16_t offset = *(const volatile uint16_t *)(env + 20u);
        index = *(const volatile uint8_t *)(env + 13u);
        value = (uint16_t)((int32_t)limit - (int32_t)offset
                           + (int32_t)limit / -20);
    } else {
        return 0;
    }

    typedef uint32_t (*platform_fn)(uint32_t);
    platform_fn fn = (platform_fn)r_plf_funcs_p[47];
    uint32_t base = fn(1024u);
    *(volatile uint16_t *)(uintptr_t)(base + 90u * index + 32u) = value;
    return base;
}
