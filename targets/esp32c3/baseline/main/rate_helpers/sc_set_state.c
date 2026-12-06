/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_data;

uint32_t sc_set_state(uint32_t state, uint32_t index)
{
    uint32_t offset = index * UINT32_C(20);
    uintptr_t address = (uintptr_t)g_config_data + offset;

    *(uint8_t *)address = (uint8_t)state;
    return state;
}
