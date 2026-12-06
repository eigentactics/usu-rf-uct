/*
 * Reconstructed EFR32xG21 RAIL RX transition validation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_a690160bdcee277d32012935fb6dead8(uint8_t mode);
extern uint32_t sli_rail_c232eb9695d8ec51969199511f1ffdbc(void *handle, const uint8_t *transitions);

uint32_t sli_rail_992a3700fea39ab020ab6087e28c16df(void *handle, const uint8_t *transitions)
{
    const uint8_t success = transitions[0];
    if (!sli_rail_a690160bdcee277d32012935fb6dead8(success)) {
        return 33;
    }
    const uint8_t error = transitions[1];
    if (!sli_rail_a690160bdcee277d32012935fb6dead8(error) || ((success | error) & 4)) {
        return 33;
    }
    return sli_rail_c232eb9695d8ec51969199511f1ffdbc(handle, transitions);
}
