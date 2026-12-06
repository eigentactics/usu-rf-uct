/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ic_del_key(uint32_t, uint8_t *, uint32_t);

int esp_wifi_del_key_internal(uint32_t arg0, uint8_t *arg1, uint32_t arg2)
{
    return ic_del_key(arg0, arg1, arg2);
}
