/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t g_mesh_max_layer;
extern uint16_t mesh_w50_value_11;
extern uint8_t mesh_w50_option_10[7];

uint32_t mesh_chain_header_add_ttl(uint32_t ttl)
{
    uint32_t limit = (uint32_t)g_mesh_max_layer * 2u;

    /* The original branch compares signed RV32 register values. */
    if ((ttl & UINT32_C(0x80000000)) == 0 && ttl >= limit)
        return 0;

    *(volatile uint16_t *)&mesh_w50_value_11 = (uint16_t)ttl;

    uint32_t value_addr = (uint32_t)(uintptr_t)&mesh_w50_value_11;
    volatile uint8_t *option = mesh_w50_option_10;

    option[0] = 6;
    option[1] = 2;
    option[3] = (uint8_t)value_addr;
    option[4] = (uint8_t)(value_addr >> 8);
    option[2] = 0;
    option[5] = (uint8_t)(value_addr >> 16);
    option[6] = (uint8_t)(value_addr >> 24);

    return (uint32_t)(uintptr_t)mesh_w50_option_10;
}
