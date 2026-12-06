/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_bb_v2_tx_set(uint32_t);
extern void bt_bb_v2_rx_set(uint32_t);
extern void bt_bb_filter_sel(void);
extern void bt_bb_v2_version(void);

void bt_bb_v2_init_cmplx(uint32_t report_version)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6000e0c4u;
    volatile uint32_t *const config =
        (volatile uint32_t *)(uintptr_t)0x600060fcu;

    *control = *control | 0x02000000u;

    bt_bb_v2_tx_set(0u);
    bt_bb_v2_rx_set(4u);
    bt_bb_filter_sel();

    *config = (*config & 0xffff00ffu) | 0x0000c800u;
    *control = *control & 0xfdffffffu;

    if (report_version != 0u)
        bt_bb_v2_version();
}
