/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void **r_ip_funcs_p;
extern void *p_llm_env;
extern uint32_t r_llm_adv_rep_flow_control_check(uint32_t, uint32_t);

/* Use a separate C identifier to keep this an external memcmp call. */
extern int flow_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint8_t *(*flow_state_fn)(uint32_t, uint32_t);
typedef uint32_t flow_counter_t __attribute__((__may_alias__));

uint32_t r_llm_adv_rep_flow_control_check_eco(uint32_t report,
                                             uint32_t address)
{
    flow_state_fn get_state = (flow_state_fn)r_ip_funcs_p[581];
    uint8_t *state = get_state(report, address);

    if (state[0] != 0 && report != 0 && address != 0) {
        uint8_t mode = ((const uint8_t *)p_llm_env)[215];

        if ((mode == 1 ||
             (mode == 2 && ((const uint8_t *)(uintptr_t)report)[22] == 0)) &&
            flow_memcmp((const void *)(uintptr_t)address, state + 2, 6) == 0) {
            flow_counter_t *counter = (flow_counter_t *)(state + 8);
            *counter += 1u;
        }
    }

    return r_llm_adv_rep_flow_control_check(report, address);
}
