/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint32_t sar_tx;

uint8_t bt_mesh_get_sar_mrc(void)
{
    uint32_t word = sar_tx;
    return (uint8_t)((word >> 20) & UINT32_C(0xF));
}
