/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_le_adv_flow_env[];

typedef uint16_t adv_flow_count_t __attribute__((__may_alias__));

uint32_t r_llm_ble_update_adv_flow_control(uint32_t value)
{
    if (((volatile uint8_t *)llm_le_adv_flow_env)[2] != 0) {
        volatile adv_flow_count_t *count =
            (volatile adv_flow_count_t *)(void *)llm_le_adv_flow_env;

        value += *count;
        *count = (uint16_t)value;
    }

    return value;
}
