/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ic_update_light_sleep_default_params(uint32_t, uint32_t);

void esp_wifi_internal_update_light_sleep_default_params(uint32_t arg0,
                                                        uint32_t arg1)
{
    ic_update_light_sleep_default_params(arg0, arg1);
}
