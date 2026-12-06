/*
 * Reconstructed EFR32xG21 RAIL saved radio mask restore.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RADIO_MASK_SET (*(volatile uint32_t *)UINT32_C(0xb8016064))
#define RADIO_MASK (*(volatile uint32_t *)UINT32_C(0xb8015064))

extern volatile uint16_t sli_rail_d3a45fc9a8ad0fa2b72f0be139df9c40;
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);

uint32_t sli_rail_3209015e469febd3aebf12c10b838c78(void)
{
    uint32_t state = CORE_EnterCritical();
    uint16_t mask = sli_rail_d3a45fc9a8ad0fa2b72f0be139df9c40;
    if (mask == UINT16_MAX) {
        CORE_ExitCritical(state);
        return 14;
    }
    RADIO_MASK_SET = UINT32_C(0xffff0000);
    RADIO_MASK = (uint32_t)mask << 16;
    sli_rail_d3a45fc9a8ad0fa2b72f0be139df9c40 = UINT16_MAX;
    CORE_ExitCritical(state);
    return 0;
}
