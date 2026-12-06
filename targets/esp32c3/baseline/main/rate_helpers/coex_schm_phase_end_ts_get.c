/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern uint8_t coex_schm_btdm_env[12];

typedef uint32_t coex_u32_alias __attribute__((__may_alias__));

__attribute__((section(C3_BTDM_SECTION(".iram1.2", ".text.coex_schm_phase_end_ts_get"))))
uint32_t coex_schm_phase_end_ts_get(void)
{
    return *(const volatile coex_u32_alias *)(coex_schm_btdm_env + 8);
}
