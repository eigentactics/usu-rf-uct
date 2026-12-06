/*
 * Reconstructed EFR32xG21 RAIL atomic radio timer scheduling.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t CORE_EnterAtomic(void);
extern void CORE_ExitAtomic(uint32_t state);
extern uint32_t sli_rail_46d4d880bf0f8a99b62c3197578ec82f(void *timer);
extern uint32_t sli_rail_e2c55c14e1f5adab2d585f317054a417(void *, uint32_t, uint8_t, uint32_t,
                                                       void *, uint32_t, void *);

uint32_t sli_rail_80a95b4aaea926537c097a70e34624c5(void *timer, uint32_t expiration, uint8_t mode,
                                                 void *callback, void *context)
{
    uint32_t state = CORE_EnterAtomic();
    sli_rail_46d4d880bf0f8a99b62c3197578ec82f(timer);
    uint32_t status = sli_rail_e2c55c14e1f5adab2d585f317054a417(timer, expiration, mode, 0,
                                                             callback, 0, context);
    CORE_ExitAtomic(state);
    return status;
}
