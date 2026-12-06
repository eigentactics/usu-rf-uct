/*
 * Reconstructed EFR32xG21 RAIL timer-driver wakeup scheduling.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern void sli_rail_e2212ef4ea18c99688470892edcd760e(void);
extern uint32_t sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f(uint32_t, uint32_t, void (*)(void), void *);

uint32_t sli_rail_8931cfe3636cb537526bf64506d3cb6d(uint32_t deadline)
{
    return sli_rail_ac518f867270b9f0917e2ebaa1bf7e9f(deadline, 0, sli_rail_e2212ef4ea18c99688470892edcd760e, 0);
}
