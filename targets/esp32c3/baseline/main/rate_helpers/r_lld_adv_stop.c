/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t adv_env_word_t __attribute__((__may_alias__));
typedef void (*osi_irq_fn_t)(void);
typedef void (*ip_stop_fn_t)(uint32_t, uint32_t, uint32_t);
typedef uintptr_t (*plf_base_fn_t)(uint32_t);

uint32_t r_lld_adv_stop(uint32_t activity_id)
{
    ((osi_irq_fn_t)r_osi_funcs_p[5])();

    uintptr_t slot = (uintptr_t)lld_adv_env + (activity_id << 2);
    uintptr_t env_addr = *(const volatile adv_env_word_t *)slot;
    uint32_t result = 12;

    if (env_addr != 0) {
        volatile uint8_t *env = (volatile uint8_t *)env_addr;
        uint8_t state = env[137];

        result = 0;
        if (state == 0) {
            ((ip_stop_fn_t)r_ip_funcs_p[104])(activity_id, 1, 0);
        } else if (state == 1) {
            uint32_t index = env[135];
            uintptr_t base = ((plf_base_fn_t)r_plf_funcs_p[47])(1024);
            *(volatile uint16_t *)(base + 32u + 90u * index) = 1;

            volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)0x60031000u;
            uint32_t value = *reg;
            *reg = value | 0x02000000u;
            env[137] = 2;
        }
    }

    ((osi_irq_fn_t)r_osi_funcs_p[6])();
    return result;
}
