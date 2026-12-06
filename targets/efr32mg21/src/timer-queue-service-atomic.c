/*
 * Reconstructed EFR32xG21 RAIL atomic timer queue service.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e(void);
extern void sli_rail_2af208258cadf4bd85c12ebb02c90137(uint32_t now);

void sli_rail_e2212ef4ea18c99688470892edcd760e(void)
{
    uint32_t atomic = CORE_EnterAtomic();
    sli_rail_2af208258cadf4bd85c12ebb02c90137(sli_rail_47ca1afb9bdf7beb1cf53c552f662e9e());
    CORE_ExitAtomic(atomic);
}
