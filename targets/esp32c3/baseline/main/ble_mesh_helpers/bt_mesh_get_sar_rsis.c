/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sar_rx;

uint8_t bt_mesh_get_sar_rsis(void)
{
    return (uint8_t)((sar_rx >> 12) & UINT32_C(0x0f));
}
