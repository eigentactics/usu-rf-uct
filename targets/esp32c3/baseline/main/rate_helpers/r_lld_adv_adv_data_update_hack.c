/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t adv_adv_data_need_to_set[10];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint32_t ke_msg_is_in_queue(uint32_t);

typedef uint16_t adv_u16 __attribute__((__may_alias__));
typedef uint32_t adv_u32 __attribute__((__may_alias__));

/* These signatures describe the argument and return registers at each call site. */
typedef uint32_t (*adv_call1)(uint32_t);
typedef void (*adv_enter)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*adv_update)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);
typedef uint32_t (*adv_report)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_adv_adv_data_update_hack(uint32_t index, uint32_t length,
                                      uint32_t data)
{
    ((adv_enter)r_osi_funcs_p[5])(index, length, data);

    uintptr_t slot = (uintptr_t)lld_adv_env + (index << 2);
    uintptr_t env = *(const volatile adv_u32 *)slot;
    uint32_t result;

    if (env == 0) {
        result = ke_msg_is_in_queue(519);
        if (result == 0)
            result = ((adv_report)r_plf_funcs_p[3])(index, 0, "lld_adv.c",
                                                   3646);
    } else if (*(const volatile uint8_t *)(env + 137) == 0) {
        result = ((adv_update)r_ip_funcs_p[95])(index, length, data, 1, 0);
    } else {
        result = *(const volatile adv_u16 *)(env + 36);
        if (result != 0)
            result = ((adv_call1)r_ip_funcs_p[54])(result);

        env = *(const volatile adv_u32 *)slot;
        *(volatile adv_u16 *)(env + 40) = (uint16_t)length;
        *(volatile adv_u16 *)(env + 36) = (uint16_t)data;
        if (length == 0)
            adv_adv_data_need_to_set[index] = 1;
    }

    return ((adv_call1)r_osi_funcs_p[6])(result);
}
