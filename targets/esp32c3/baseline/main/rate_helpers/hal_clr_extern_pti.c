/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "coexist/coexist.h"

void hal_clr_extern_pti(void)
{
    COEX_REG(COEX_HW_EXT_PTI_REG) &= ~0x0000f000u;
    COEX_REG(COEX_HW_EXT_PTI_REG) &= ~0x00000f00u;
    COEX_REG(COEX_HW_EXT_PTI_REG) &= ~0x000000f0u;
    COEX_REG(COEX_HW_EXT_PTI_REG) &= ~0x0000000fu;
}
