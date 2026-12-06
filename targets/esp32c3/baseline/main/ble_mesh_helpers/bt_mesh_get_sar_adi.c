/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sar_rx;

uint8_t bt_mesh_get_sar_adi(void)
{
    return (uint8_t)((sar_rx >> 5) & UINT32_C(7));
}
