/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "pp/trc.h"

extern void wifi_log(int, int, int, const char *, ...);

void rc_disable_trc(uint8_t ifx, const uint8_t *addr, uint8_t index)
{
    volatile uint32_t *const ifx_mask = &trc_ctl.ifx_mask[ifx];
    const uint32_t saved_mask = *ifx_mask;
    const uint32_t bit = UINT32_C(1) << (index & 31u);

    if ((saved_mask & bit) == 0 ||
        memcmp(g_per_conn_trc[index]->addr, addr, 6) != 0) {
        wifi_log(6, 2048, 2, "rm mis");
        return;
    }
    volatile uint32_t *const active_mask = &trc_ctl.active_mask;
    const uint32_t saved_active = *active_mask;
    *ifx_mask = saved_mask & ~bit;
    *active_mask = saved_active & ~bit;
}
