/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

int hal_mac_set_csi(uint32_t enable)
{
    if (g_wifi_menuconfig.csi_enable == 0)
        return -1;

    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x6003309c);
    uint32_t value = *reg;

    if (enable != 0)
        value |= UINT32_C(0x00800000);
    else
        value &= UINT32_C(0xff7fffff);

    *reg = value;
    return 0;
}
