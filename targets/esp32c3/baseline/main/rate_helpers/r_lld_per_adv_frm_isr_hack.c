/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t periodic_adv_data_need_to_set[10];
extern uint8_t lld_per_adv_env[];
extern void **r_ip_funcs_p;
extern uint32_t r_lld_per_adv_frm_isr(uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*ip_callback_t)(uint32_t, uint32_t, uint32_t,
                              uint32_t, uint32_t);

__attribute__((section(".iram1.2")))
uint32_t r_lld_per_adv_frm_isr_hack(uint32_t a0, uint32_t a1, uint32_t a2)
{
    volatile uint8_t *pending = &periodic_adv_data_need_to_set[a0];

    if (*pending != 0) {
        uint32_t env_addr =
            *(const alias_u32 *)(const void *)(lld_per_adv_env + 4u * a0);
        *(volatile alias_u32 *)((uintptr_t)env_addr + 36u) = 0;

        ip_callback_t callback = (ip_callback_t)r_ip_funcs_p[724u / 4u];
        callback(a0, 0, 0, 1, 1);
        *pending = 0;
    }

    return r_lld_per_adv_frm_isr(a0, a1, a2);
}
