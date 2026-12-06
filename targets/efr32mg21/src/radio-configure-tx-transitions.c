/*
 * Reconstructed EFR32xG21 RAIL TX transition validation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_a690160bdcee277d32012935fb6dead8(uint8_t mode);
extern uint32_t sli_rail_7bc23e10f52e56d9fc3392da3f1c2215(void *handle, const uint8_t *transitions);

uint32_t sli_rail_9dae83c5a5b496ad1ace0cccba141a93(void *handle, const uint8_t *transitions)
{
    if (!sli_rail_a690160bdcee277d32012935fb6dead8(transitions[0])) {
        return 33;
    }
    const uint8_t error = transitions[1];
    if (!sli_rail_a690160bdcee277d32012935fb6dead8(error) || error == 4) {
        return 33;
    }
    return sli_rail_7bc23e10f52e56d9fc3392da3f1c2215(handle, transitions);
}
