/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_em_clean(uint32_t base, uint32_t size);
extern void rw_v9_init_em_radio_table(void);
extern void rw_le_v9_prep_et(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t);
extern void rw_le_v9_set_etptr(uint32_t address);
extern void rw_le_v9_set_currentrxdescptr(uint32_t address);
extern uint32_t rf_rw_v9_le_enable(void);

uint32_t rw_le_pq_ET_init(void)
{
    rw_le_v9_em_clean(0x3fcd0000u, 1024u);
    rw_v9_init_em_radio_table();
    rw_le_v9_prep_et(
        0x3fcd0100u, 15u, 0u, 0u, 0u, 0u, 0u, 0u,
        2u, 0u, 0u, 0x1fe68100u, 0u, 1000u, 0u, 0u, 15u, 0u);
    rw_le_v9_set_etptr(0x3fcd0100u);
    rw_le_v9_set_currentrxdescptr(0x3fcd02c0u);

    /* The original leaves the enable call's a0 unchanged through return. */
    uint32_t result = rf_rw_v9_le_enable();
    volatile uint32_t *const word = (volatile uint32_t *)(uintptr_t)0x3fcd0200u;
    *word |= 0x00400000u;
    return result;
}
