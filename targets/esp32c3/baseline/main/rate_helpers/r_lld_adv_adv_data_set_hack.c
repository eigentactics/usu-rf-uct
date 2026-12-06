/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_plf_funcs_p;

extern uint32_t r_lld_adv_adv_data_set(uint32_t, uint32_t, uint32_t,
                                      uint32_t, uint32_t);

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef uint16_t adv_halfword_t __attribute__((__may_alias__));
typedef uint32_t (*plf_addr_fn_t)(uint32_t);

uint32_t r_lld_adv_adv_data_set_hack(uint32_t index, uint32_t arg1,
                                    uint32_t arg2, uint32_t arg3,
                                    uint32_t arg4)
{
    uintptr_t env_slot = (uintptr_t)lld_adv_env + (index << 2);
    uintptr_t env = *(const volatile env_word_t *)env_slot;

    plf_addr_fn_t get_addr = (plf_addr_fn_t)(uintptr_t)r_plf_funcs_p[47];
    uintptr_t base = get_addr(UINT32_C(0x1400));
    uintptr_t addr = base + index * UINT32_C(126) + UINT32_C(4);
    uint16_t saved = *(const volatile adv_halfword_t *)addr;

    uint32_t result = r_lld_adv_adv_data_set(index, arg1, arg2, arg3, arg4);

    if ((*(const volatile adv_halfword_t *)(env + 116u) & 0x10u) != 0u &&
        arg3 != 0u && saved != 0u) {
        volatile adv_halfword_t *field =
            (volatile adv_halfword_t *)(env + 126u);
        if (*field == saved)
            *field = 0;
    }

    return result;
}
