/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Retail (librftest.a esp_phy_api.o +0x0) is a bare tail call: auipc t1 / jr t1 to
 * esp_ble_tx_func with a0..a6 untouched, so the wrapper takes and forwards the
 * callee's seven arguments. */
extern uint32_t esp_ble_tx_func(uint32_t power, uint32_t channel, uint32_t length,
                                uint32_t data_type, uint32_t sync_word,
                                uint32_t rate, uint32_t tx_count);

uint32_t esp_phy_ble_tx(uint32_t power, uint32_t channel, uint32_t length,
                        uint32_t data_type, uint32_t sync_word,
                        uint32_t rate, uint32_t tx_count)
{
    return esp_ble_tx_func(power, channel, length, data_type, sync_word, rate, tx_count);
}
