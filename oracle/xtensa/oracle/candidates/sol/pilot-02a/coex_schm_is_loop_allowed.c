/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_env[64];

uint32_t coex_schm_is_loop_allowed(void)
{
    uint16_t field_at_6 = *(const volatile uint16_t *)(const void *)(coex_schm_env + 6);
    uint32_t field_at_8 = *(const volatile uint32_t *)(const void *)(coex_schm_env + 8);
    uint16_t field_at_56 = *(const volatile uint16_t *)(const void *)(coex_schm_env + 56);
    uint16_t field_at_60 = *(const volatile uint16_t *)(const void *)(coex_schm_env + 60);

    unsigned int count = (field_at_6 != 0) + (field_at_8 != 0)
                       + (field_at_56 != 0) + (field_at_60 != 0);

    return count >= 2;
}
