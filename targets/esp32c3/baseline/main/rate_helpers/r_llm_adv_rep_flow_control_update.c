/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_le_adv_flow_env[];
extern void *p_llm_env;

typedef uint16_t flow_u16 __attribute__((__may_alias__));
typedef uint32_t flow_u32 __attribute__((__may_alias__));

uint32_t r_llm_adv_rep_flow_control_update(void)
{
    uint32_t enabled = llm_le_adv_flow_env[2];

    if (enabled == 0 || ((const uint8_t *)p_llm_env)[215] != 1)
        return 0;

    flow_u16 *remaining = (flow_u16 *)(void *)llm_le_adv_flow_env;
    uint16_t count = *remaining;

    if (count != 0) {
        *remaining = (uint16_t)(count - 1);
        return 0;
    }

    flow_u32 *dropped = (flow_u32 *)(void *)(llm_le_adv_flow_env + 4);
    *dropped += UINT32_C(1);
    return enabled;
}
