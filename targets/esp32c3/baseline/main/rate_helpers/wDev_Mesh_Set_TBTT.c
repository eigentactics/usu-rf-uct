/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void hal_mac_tsf_set_time(uint8_t, uint32_t, uint32_t);

void wDev_Mesh_Set_TBTT(uint32_t first, uint32_t second)
{
    hal_mac_tsf_set_time(1, first, second);
}
