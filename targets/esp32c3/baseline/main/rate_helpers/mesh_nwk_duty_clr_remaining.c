/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t esp_mesh_remain_nwk_duty[15];

uint32_t mesh_nwk_duty_clr_remaining(void)
{
    __asm__ volatile (
        "sw zero, 0(%0)\n\t"
        "sw zero, 4(%0)\n\t"
        "sw zero, 8(%0)\n\t"
        "sh zero, 12(%0)\n\t"
        "sb zero, 14(%0)"
        :
        : "r" (esp_mesh_remain_nwk_duty)
        : "memory"
    );
    return 0;
}
