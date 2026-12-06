/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*cca_callback_t)(uint32_t);

uint32_t r_lld_cca_short_control_signal_trans(uint32_t enable)
{
    if (enable == 0)
        return 0;

    uintptr_t env = *(volatile uint32_t *)&p_lld_cca;
    uint32_t limit = *(volatile uint16_t *)(env + 14u) / 10u;
    uint32_t elapsed = *(volatile uint16_t *)(env + 20u);
    uintptr_t records = *(volatile uint32_t *)(env + 40u);
    uint32_t record_index = *(volatile uint8_t *)(env + 8u);

    if (elapsed >= limit) {
        volatile uint8_t *flags =
            (volatile uint8_t *)(records + 12u * record_index);
        void *volatile *table = *(void **volatile *)&r_ip_funcs_p;
        cca_callback_t callback = (cca_callback_t)(uintptr_t)table[606];
        uint32_t result = callback(1u);
        *flags = (uint8_t)(*flags | 0x10u);
        return result;
    }

    uint16_t remaining = (uint16_t)(limit - elapsed);
    uint32_t index = *(volatile uint8_t *)(env + 13u);
    void *volatile *table = *(void **volatile *)&r_plf_funcs_p;
    cca_callback_t callback = (cca_callback_t)(uintptr_t)table[47];
    uint32_t base = callback(1024u);
    uint16_t previous =
        *(volatile uint16_t *)(base + 90u * index + 32u);
    *(volatile uint16_t *)(env + 22u) = previous;

    uintptr_t current_env = *(volatile uint32_t *)&p_lld_cca;
    index = *(volatile uint8_t *)(current_env + 13u);
    table = *(void **volatile *)&r_plf_funcs_p;
    callback = (cca_callback_t)(uintptr_t)table[47];
    base = callback(1024u);
    *(volatile uint16_t *)(base + 90u * index + 32u) = remaining;
    return base;
}
