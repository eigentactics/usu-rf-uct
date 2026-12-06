/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t lld_le_pkt_err_en(uint32_t a0);

uint32_t esp_ble_rxerr_record_en(uint32_t a0)
{
    return lld_le_pkt_err_en(a0);
}
