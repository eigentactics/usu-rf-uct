/*
 * Reconstructed EFR32xG21 RAIL radio event mask configuration.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct radio_event_state {
    uint8_t reserved[36];
    uint8_t flags;
    uint8_t reserved_after_flags[299];
    uint32_t mask_low;
    uint32_t mask_high;
};

extern void sli_rail_e56520736dccfc6b4febe00b533ea27a(uint32_t, uint32_t, uint32_t,
                                                     uint32_t, uint32_t, uint32_t);
extern uint64_t sli_rail_45e98292b11a528e9c15f82e1aa2d629(volatile struct radio_event_state *, uint32_t);
extern void sli_rail_d1d4eb521738daaaf990d077e5426baf(void *, uint64_t);

uint32_t sli_rail_2a4da4d01b26a7f90998f094ef0d126c(volatile struct radio_event_state *state,
                                                     uint32_t unused, uint32_t mask_low, uint32_t mask_high,
                                                     uint32_t events_low, uint32_t events_high)
{
    (void)unused;
    const uint32_t old_low = state->mask_low;
    const uint32_t old_high = state->mask_high;
    state->mask_low = (old_low & ~mask_low) | (events_low & mask_low);
    state->mask_high = (old_high & ~mask_high) | (events_high & mask_high);

    mask_low &= ~UINT32_C(1);
    mask_high &= ~UINT32_C(0x8000);
    sli_rail_e56520736dccfc6b4febe00b533ea27a(mask_low, mask_high, events_low & mask_low,
                                           (events_high & mask_high) | 0x202u, 0, 0);
    if ((state->flags & 2u) && (state->mask_high & 0x200u)) {
        const uint64_t events = sli_rail_45e98292b11a528e9c15f82e1aa2d629(state, 0x110000u);
        state->flags = state->flags & ~2u;
        sli_rail_d1d4eb521738daaaf990d077e5426baf((void *)state, events);
    }
    return 0;
}
