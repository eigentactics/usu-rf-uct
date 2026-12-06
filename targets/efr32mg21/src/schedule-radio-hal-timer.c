/*
 * Reconstructed EFR32xG21 RAIL radio HAL timer scheduling.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef void (*radio_action_t)(uint32_t, uint32_t);
typedef uint32_t (*radio_status_t)(void);

extern volatile uint32_t sli_rail_e596de4f8292ec5a59bf4d802ccf94ce;
extern volatile uint32_t sli_rail_8b603bfacbd416d9fed4157d0fe5952f;
extern volatile uint8_t sli_rail_788a850e8c59ec185d8b5df36a1937cc;
extern volatile uint32_t sli_rail_ed16766c587fa63e77da03f1b51ef62a;
extern radio_action_t volatile sli_rail_e249e111bd82b72456bdb4a8b657bbcc[];
extern uint32_t sli_rail_7d21fe302d0d5665ba214fb0ae622db7(void);
extern void sli_rail_e56520736dccfc6b4febe00b533ea27a(uint32_t, uint32_t, uint32_t,
                                                     uint32_t, uint32_t, uint32_t);
extern void sli_rail_4f93cdd7aecf168775f2a95c9141aec8(uint32_t);
extern uint32_t sli_rail_30b95b9e98ec0997b2a8f05421916f4a(uint32_t, uint32_t *, uint32_t, uint32_t);
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t);

uint32_t sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f(uint32_t when, uint32_t mode,
                                                     uint32_t owner, uint32_t context)
{
    if (mode == 2) {
        return sli_rail_7d21fe302d0d5665ba214fb0ae622db7();
    }

    const uint32_t saved = CORE_EnterCritical();
    const uint32_t current = sli_rail_e596de4f8292ec5a59bf4d802ccf94ce;
    if (current && current != owner) {
        CORE_ExitCritical(saved);
        sli_rail_e596de4f8292ec5a59bf4d802ccf94ce = 0;
        return 33;
    }

    sli_rail_8b603bfacbd416d9fed4157d0fe5952f = context;
    sli_rail_e596de4f8292ec5a59bf4d802ccf94ce = owner;
    sli_rail_e56520736dccfc6b4febe00b533ea27a(0, 0, 0, 0, 1, 1);
    sli_rail_788a850e8c59ec185d8b5df36a1937cc = 0;
    sli_rail_4f93cdd7aecf168775f2a95c9141aec8(2);
    const uint32_t ready = sli_rail_30b95b9e98ec0997b2a8f05421916f4a(2, &when, mode, 0);
    sli_rail_ed16766c587fa63e77da03f1b51ef62a = when;
    if (!ready) {
        CORE_ExitCritical(saved);
        sli_rail_e596de4f8292ec5a59bf4d802ccf94ce = 0;
        return 33;
    }

    const radio_status_t status = (radio_status_t)(void (*)(void))sli_rail_e249e111bd82b72456bdb4a8b657bbcc[0];
    if (status() == 33) {
        sli_rail_e249e111bd82b72456bdb4a8b657bbcc[1](2, 1);
    }
    CORE_ExitCritical(saved);
    return 0;
}
