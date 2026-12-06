/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ic_update_modem_sleep_default_params(uint32_t, uint32_t, uint32_t);

void esp_wifi_internal_update_modem_sleep_default_params(uint32_t a,
                                                        uint32_t b,
                                                        uint32_t c)
{
    ic_update_modem_sleep_default_params(a, b, c);
}
