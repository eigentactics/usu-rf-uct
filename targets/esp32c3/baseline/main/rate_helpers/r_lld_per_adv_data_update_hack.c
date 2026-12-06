/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern uint8_t lld_per_adv_env[];
extern uint8_t periodic_adv_data_need_to_set[10];
extern uint32_t r_lld_per_adv_data_update(void *, uint32_t, uint32_t);

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint32_t (*osi_call_t)(uint32_t);

uint32_t r_lld_per_adv_data_update_hack(void *activity, uint32_t data, uint32_t arg2)
{
    uint32_t index = (uint32_t)(uintptr_t)activity;
    uint32_t a0 = r_lld_per_adv_data_update(activity, data, arg2);

    a0 = ((osi_call_t)r_osi_funcs_p[5])(a0);

    uintptr_t slot = (uintptr_t)lld_per_adv_env + (index << 2);
    uint32_t env = *(const env_word_t *)slot;

    if (env != 0 && *(const uint8_t *)((uintptr_t)env + 83u) != 0 &&
        data == 0) {
        uint8_t *pending = &periodic_adv_data_need_to_set[index];
        *pending = 1;
        a0 = (uint32_t)(uintptr_t)pending;
    }

    return ((osi_call_t)r_osi_funcs_p[6])(a0);
}
