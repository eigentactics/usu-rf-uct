/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Retail (librftest.a esp_phy_api.o +0x0) is a bare tail call: auipc t1 / jr t1 to
 * esp_ble_rx_func with a0..a2 (chan, syncw, rate) untouched, so the wrapper takes and
 * forwards the callee's three arguments. */
extern uint32_t esp_ble_rx_func(uint32_t chan, uint32_t syncw, uint32_t rate);

uint32_t esp_phy_ble_rx(uint32_t chan, uint32_t syncw, uint32_t rate)
{
    return esp_ble_rx_func(chan, syncw, rate);
}
