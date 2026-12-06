/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"


uint32_t rom1_read_sar2_code(void)
{
    _Alignas(16) unsigned char result[24];

    ((void (*)(void))g_phyFuns->pkdet_vol_start)();
    ((void (*)(void *))g_phyFuns->read_sar_dout)(result);

    return (uint32_t)result[2] | ((uint32_t)result[3] << 8);
}
