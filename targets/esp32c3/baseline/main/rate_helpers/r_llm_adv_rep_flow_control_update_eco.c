/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern uint32_t r_llm_adv_rep_flow_control_update(uint32_t, uint32_t);

uint32_t r_llm_adv_rep_flow_control_update_eco(uint32_t arg0, uint32_t arg1)
{
    const uint8_t *env = (const uint8_t *)p_llm_env;
    const uint8_t *report = (const uint8_t *)(uintptr_t)arg0;
    const uint8_t mode = env[215];

    if ((mode == 1 || (mode == 2 && (report[21] & 0x10u) != 0)) &&
        report[32] > 31u) {
        return 1;
    }

    typedef uint32_t (*flow_check_fn)(uint32_t, uint32_t);
    flow_check_fn check = (flow_check_fn)r_ip_funcs_p[565];

    if (check(arg0, arg1) == 0) {
        return 1;
    }

    return r_llm_adv_rep_flow_control_update(arg0, arg1);
}
