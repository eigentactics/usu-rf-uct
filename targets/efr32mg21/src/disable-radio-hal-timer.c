/*
 * Reconstructed EFR32xG21 RAIL radio HAL timer shutdown.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef void (*radio_callback_t)(uint32_t, uint32_t);

extern volatile uint32_t sli_rail_e596de4f8292ec5a59bf4d802ccf94ce;
extern radio_callback_t volatile sli_rail_e249e111bd82b72456bdb4a8b657bbcc[];
extern void sli_rail_e56520736dccfc6b4febe00b533ea27a(uint32_t, uint32_t, uint32_t,
                                                     uint32_t, uint32_t, uint32_t);
extern void sli_rail_4f93cdd7aecf168775f2a95c9141aec8(uint32_t channel);
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);

uint32_t sli_rail_7d21fe302d0d5665ba214fb0ae622db7(void)
{
    const uint32_t state = CORE_EnterCritical();
    sli_rail_e56520736dccfc6b4febe00b533ea27a(0, 0, 0, 0, 1, 0);
    sli_rail_4f93cdd7aecf168775f2a95c9141aec8(2);
    sli_rail_e596de4f8292ec5a59bf4d802ccf94ce = 0;
    sli_rail_e249e111bd82b72456bdb4a8b657bbcc[1](2, 0);
    CORE_ExitCritical(state);
    return 0;
}
