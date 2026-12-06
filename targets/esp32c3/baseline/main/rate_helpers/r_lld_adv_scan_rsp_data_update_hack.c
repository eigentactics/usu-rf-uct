/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t adv_scan_rsp_data_need_to_set[10];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint32_t ke_msg_is_in_queue(uint32_t);

typedef uint32_t adv_word_t __attribute__((__may_alias__));
typedef uint16_t adv_halfword_t __attribute__((__may_alias__));

uint32_t r_lld_adv_scan_rsp_data_update_hack(uint32_t adv_id,
                                            uint32_t length,
                                            uint32_t buffer)
{
    typedef void (*enter_fn)(uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*exit_fn)(uint32_t);
    typedef uint32_t (*update_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t);
    typedef uint32_t (*release_fn)(uint32_t);
    typedef uint32_t (*report_fn)(uint32_t, uint32_t, const char *,
                                   uint32_t);

    ((enter_fn)r_osi_funcs_p[5])(adv_id, length, buffer);

    const volatile adv_word_t *slot =
        (const volatile adv_word_t *)((uintptr_t)lld_adv_env + (adv_id << 2));
    uintptr_t env = *slot;
    uint32_t result;

    if (env == 0) {
        result = ke_msg_is_in_queue(519);
        if (result == 0)
            result = ((report_fn)r_plf_funcs_p[3])(adv_id, 0, "lld_adv.c", 3686);
    } else if (*(const volatile uint8_t *)(env + 137) == 0) {
        result = ((update_fn)r_ip_funcs_p[118])(adv_id, length, buffer, 1, 0);
    } else {
        result = *(const volatile adv_halfword_t *)(env + 38);
        if (result != 0)
            result = ((release_fn)r_ip_funcs_p[54])(result);

        env = *slot;
        *(volatile adv_halfword_t *)(env + 42) = (uint16_t)length;
        *(volatile adv_halfword_t *)(env + 38) = (uint16_t)buffer;
        if (length == 0)
            adv_scan_rsp_data_need_to_set[adv_id] = 1;
    }

    return ((exit_fn)r_osi_funcs_p[6])(result);
}
