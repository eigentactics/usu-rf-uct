/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_encrypt_enable;
extern uint32_t g_pwd_max_len;
extern uint32_t g_sync_min;
extern uint32_t g_sync_len_min;

static void store_low16_le(uint32_t *word, uint16_t value)
{
    unsigned char *bytes = (unsigned char *)word;
    bytes[0] = (unsigned char)value;
    bytes[1] = (unsigned char)(value >> 8);
}

uint32_t esp_smartconfig_internal_set_encrypt(uint32_t enable)
{
    *(unsigned char *)&g_encrypt_enable = (unsigned char)enable;

    if (enable != 0) {
        store_low16_le(&g_pwd_max_len, 99);
        store_low16_le(&g_sync_min, 412);
        store_low16_le(&g_sync_len_min, 474);
    }

    return 0;
}
