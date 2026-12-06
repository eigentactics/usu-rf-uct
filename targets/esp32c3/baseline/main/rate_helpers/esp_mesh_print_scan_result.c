/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_print_scan_result_enable;

uint32_t esp_mesh_print_scan_result(uint32_t value)
{
    s_mesh_print_scan_result_enable = (uint8_t)value;
    return 0;
}
