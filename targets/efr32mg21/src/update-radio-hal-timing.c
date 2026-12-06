/*
 * Reconstructed EFR32xG21 RAIL radio HAL timing parameter update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define TIMING_WORD(offset) (*(volatile uint32_t *)(radio + (offset)))
#define TIMING_US_SHORT (*(const volatile uint16_t *)(radio + 308))
#define RADIO_TIMING_CONTROL (*(const volatile uint32_t *)UINT32_C(0xb0001ffc))

extern void sli_rail_970d9248a37232567f89ad6c94dd6fe8(volatile void *timing, uint32_t control,
                                                    uintptr_t registers, uint32_t count);

static uint32_t maximum(uint32_t requested, uint32_t minimum)
{
    return requested < minimum ? minimum : requested;
}

uint32_t sli_rail_232a85da35fb8aa0cd28c39542df9730(volatile uint8_t *radio,
                                                    volatile uint32_t timing[7])
{
    uint32_t first = timing[0];
    const uint32_t short_us = TIMING_US_SHORT;
    const uint32_t first_default = first == UINT32_MAX;
    if (first_default) {
        first = TIMING_WORD(256);
    }
    const uint32_t third = timing[2];
    if (first_default) {
        timing[0] = first;
    }
    if (timing[1] == UINT32_MAX) {
        timing[1] = TIMING_WORD(268);
    }
    const uint32_t third_us = third == UINT32_MAX ? TIMING_WORD(264) : maximum(third, short_us + 90);
    const uint32_t fourth = timing[3];
    timing[2] = third_us;
    const uint32_t fourth_us = fourth == UINT32_MAX ? TIMING_WORD(260) : maximum(fourth, short_us + 120);
    const uint32_t fifth = timing[4];
    timing[3] = fourth_us;
    if (fifth == UINT32_MAX) {
        timing[4] = TIMING_WORD(248);
    }
    if (timing[5] == UINT32_MAX) {
        timing[5] = TIMING_WORD(252);
    }
    if (timing[6] == UINT32_MAX) {
        timing[6] = TIMING_WORD(272);
    }
    const uint32_t requested_last = timing[6];
    const uint32_t last = requested_last ? maximum(requested_last, short_us + 90) : 100u;
    first = timing[0];
    timing[6] = last;
    if (first) {
        first = maximum(first, 90);
    }
    TIMING_WORD(264) = third_us;
    const uint32_t second = timing[1];
    TIMING_WORD(256) = first;
    TIMING_WORD(260) = fourth_us;
    TIMING_WORD(268) = second;
    TIMING_WORD(272) = last;
    TIMING_WORD(248) = timing[4];
    TIMING_WORD(252) = timing[5];
    sli_rail_970d9248a37232567f89ad6c94dd6fe8(radio + 248, RADIO_TIMING_CONTROL, 0xb0001f58u, 7u);
    return 0;
}
