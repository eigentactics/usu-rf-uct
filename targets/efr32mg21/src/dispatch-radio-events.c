/*
 * Reconstructed EFR32xG21 RAIL masked event dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef void (*event_handler_t)(void *handle, uint64_t events);
typedef uint64_t event_mask_t __attribute__((may_alias));

extern event_handler_t volatile sli_rail_c2ebb58c255149521632f3eb823e4fcc;

void sli_rail_d1d4eb521738daaaf990d077e5426baf(void *handle, uint64_t events)
{
    uint64_t enabled = *(const volatile event_mask_t *)((const unsigned char *)handle + 336);
    events &= enabled;
    if (events) {
        sli_rail_c2ebb58c255149521632f3eb823e4fcc(handle, events);
    }
}
