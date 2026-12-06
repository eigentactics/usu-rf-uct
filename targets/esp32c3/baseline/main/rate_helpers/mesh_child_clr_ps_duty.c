/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_ps_control[80];

typedef uint16_t mesh_u16_alias __attribute__((__may_alias__));

uint32_t mesh_child_clr_ps_duty(uint32_t child)
{
    uint32_t offset = (child + UINT32_C(8)) << 2;
    volatile uint8_t *entry = mesh_ps_control + offset;

    entry[5] = (uint8_t)(entry[5] & 0xfeu);
    *(volatile mesh_u16_alias *)(entry + 2) = 0x0100u;

    return 0;
}
