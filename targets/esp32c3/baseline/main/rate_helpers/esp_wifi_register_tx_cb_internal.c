/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ic_register_tx_cb(void *, uint8_t, uint32_t);

int esp_wifi_register_tx_cb_internal(void *cb, uint8_t type)
{
    ic_register_tx_cb(cb, type, 1u);
    return 0;
}
