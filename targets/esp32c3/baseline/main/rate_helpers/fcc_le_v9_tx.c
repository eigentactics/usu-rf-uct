/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t fcc_le_v9_tx_syncw(uint32_t, uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t fcc_le_v9_tx(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                     uint32_t arg3, uint32_t arg4, uint32_t arg5,
                     uint32_t arg6)
{
    return fcc_le_v9_tx_syncw(arg0, arg1, arg2, arg3,
                             UINT32_C(0x71764129), arg4, arg5, arg6);
}
