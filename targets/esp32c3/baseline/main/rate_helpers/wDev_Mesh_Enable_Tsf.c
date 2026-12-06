/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void hal_mac_tsf_reset(uint8_t);

void wDev_Mesh_Enable_Tsf(void)
{
    hal_mac_tsf_reset(1);
}
