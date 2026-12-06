/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void hal_disable_sta_tsf(void);

void wDev_Mesh_Disable_Tsf(void)
{
    hal_disable_sta_tsf();
}
