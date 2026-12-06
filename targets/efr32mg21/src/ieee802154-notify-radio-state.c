/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 optional radio state notification.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdbool.h>

typedef void (*radio_state_callback_t)(bool active);
extern radio_state_callback_t volatile sli_rail_1f4b458cd70474e6143b1726fe373f2d;

void sli_rail_f3943c2e36906a503d93e1ea68d18ac2(bool active)
{
    radio_state_callback_t callback = sli_rail_1f4b458cd70474e6143b1726fe373f2d;
    if (callback) {
        callback(active);
    }
}
