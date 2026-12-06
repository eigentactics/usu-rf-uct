/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern uint32_t lld_ral_valid_count(void);

uint32_t hci_le_clear_rslv_list_cmd_handler(uint32_t param, uint32_t opcode)
{
    typedef uint32_t (*predicate_fn)(void);
    typedef void (*clear_fn)(void);
    typedef void (*two_arg_fn)(uint32_t, uint32_t);

    const uint8_t *env = (const uint8_t *)p_llm_env;
    uint32_t status = 0;

    (void)param;

    if (env[198] != 0 &&
        ((predicate_fn)r_ip_funcs_p[1284 / 4])() != 0) {
        status = 12;
    } else {
        ((clear_fn)r_ip_funcs_p[632 / 4])();
        if (lld_ral_valid_count() == 0)
            ((two_arg_fn)r_modules_funcs_p[184 / 4])(6, 0);
    }

    ((two_arg_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
