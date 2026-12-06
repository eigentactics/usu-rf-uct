/*
 * Reconstructed EFR32xG21 RAIL protocol timer compare cancellation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern volatile uint8_t sli_rail_0d06f1ee4ad18ea63440e3dab85db2cd;
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);

void sli_rail_4f93cdd7aecf168775f2a95c9141aec8(uint32_t channel)
{
    volatile uint32_t *compare_clear = (volatile uint32_t *)(UINT32_C(0xb801e100) + 16u * channel);
    volatile uint32_t *interrupt_clear = (volatile uint32_t *)UINT32_C(0xb801e064);
    *compare_clear = 1;
    *interrupt_clear = UINT32_C(256) << channel;
    uint32_t state = CORE_EnterCritical();
    sli_rail_0d06f1ee4ad18ea63440e3dab85db2cd &= ~(1u << channel);
    CORE_ExitCritical(state);
}
