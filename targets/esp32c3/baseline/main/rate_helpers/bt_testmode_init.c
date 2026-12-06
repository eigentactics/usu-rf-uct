/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void coex_pti_v2(void);
extern void force_coex_timer0_wifi_v2(void);
extern uint32_t force_coex_timer0_wifi_pti_v2(uint32_t);
extern void bt_bb_v2_init_cmplx(uint32_t);
extern void bt_bb_tx_cca_set(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t);
extern uint32_t rf_rw_v9_le_init(void);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t bt_testmode_init(void)
{
    (void)MMIO32(0x60026014u);
    MMIO32(0x60026014u) = UINT32_MAX;

    (void)MMIO32(0x60026018u);
    MMIO32(0x60026018u) = 0u;

    MMIO32(0x600c0010u) |= 0x0000a000u;

    coex_pti_v2();
    force_coex_timer0_wifi_v2();
    force_coex_timer0_wifi_pti_v2(0u);
    bt_bb_v2_init_cmplx(0u);
    bt_bb_tx_cca_set(0u, 216u, 1u, 3u, 0u, 0u, 0u, 0u, 0u, 0u);
    return rf_rw_v9_le_init();
}
