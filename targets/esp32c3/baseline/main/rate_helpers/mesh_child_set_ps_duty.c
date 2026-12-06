/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_ps_control[80];

uint32_t mesh_child_set_ps_duty(uint32_t child, uint32_t duty, uint32_t type)
{
    uint32_t offset = (child + UINT32_C(8)) << 2;
    volatile uint8_t *entry = mesh_ps_control + offset;
    uint8_t flags = entry[5];

    entry[2] = (uint8_t)type;
    entry[3] = (uint8_t)duty;
    entry[5] = (uint8_t)(flags | 1u);

    return 0;
}
