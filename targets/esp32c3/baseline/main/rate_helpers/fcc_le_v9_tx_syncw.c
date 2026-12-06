/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ble_chan_trans(uint32_t);
extern void rw_le_v9_testmode_tx(uint32_t, uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t, uint32_t);
extern uint32_t fcc_le_v9_tx_hoope(uint32_t, uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

uint32_t fcc_le_v9_tx_syncw(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                           uint32_t arg3, uint32_t arg4, uint32_t arg5,
                           uint32_t arg6, uint32_t arg7)
{
    uint32_t channel = ble_chan_trans(arg1);

    if (arg7 != 0)
        return fcc_le_v9_tx_hoope(arg0, channel, arg2, arg3, arg5, arg6);

    rw_le_v9_testmode_tx(arg0, channel, arg2, arg3, arg4, arg5, arg6);

    uint32_t status = *(volatile const uint32_t *)(uintptr_t)0x600310d4u;
    return (uint32_t)phy_printf("TX done! %x\n", (unsigned int)status);
}
