/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"

int wifi_softap_max_support_num(void)
{
    /* ESP-NOW encrypted peers use the remaining key slots. */
    int32_t configured = g_wifi_menuconfig.espnow_max_encrypt_num;

    if (configured > 16)
        return 0;

    /* RV32 subtraction wraps before the signed comparison. */
    uint32_t bits = UINT32_C(17) - (uint32_t)configured;
    int32_t remaining;
    memcpy(&remaining, &bits, sizeof remaining);

    return remaining <= 14 ? remaining : 15;
}
