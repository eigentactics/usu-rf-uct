/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

/* Keep the external memcpy call. */
extern void *mt_oui_copy(void *, const void *, size_t) __asm__("memcpy");

int mt_set_user_oui(const uint8_t *oui)
{
    if (oui != NULL)
        mt_oui_copy(g_espnow_user_oui, oui, sizeof g_espnow_user_oui);

    return ESP_OK;
}
