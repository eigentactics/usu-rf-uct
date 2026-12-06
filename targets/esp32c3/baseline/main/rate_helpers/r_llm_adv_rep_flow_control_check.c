/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_le_adv_flow_env[];
extern void *p_llm_env;
extern void **r_ip_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void (*flow_callback_t)(void);

uint32_t r_llm_adv_rep_flow_control_check(void)
{
    volatile uint8_t *flow = llm_le_adv_flow_env;

    if (flow[2] == 0)
        return 0;

    ((flow_callback_t)r_ip_funcs_p[1316 / 4])();

    if (((const volatile uint8_t *)p_llm_env)[215] != 1)
        return 0;

    uint32_t enabled = flow[2];
    if (enabled == 0)
        return 0;

    if (*(const volatile alias_u16 *)(flow + 0) != 0)
        return 0;

    volatile alias_u32 *counter = (volatile alias_u32 *)(flow + 4);
    *counter = *counter + UINT32_C(1);

    return enabled;
}
