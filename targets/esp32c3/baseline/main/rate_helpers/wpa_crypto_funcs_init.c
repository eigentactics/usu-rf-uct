/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern uint8_t wpa_crypto_funcs[52];
extern void wifi_log(int, int, int, const char *, ...);

int wpa_crypto_funcs_init(const void *funcs)
{
    if (funcs == NULL) {
        wifi_log(1, 1, 1, "In function %s, fail to register function!\r\n", "wpa_crypto_funcs_init");
        return ESP_ERR_INVALID_ARG;
    }

    memcpy(wpa_crypto_funcs, funcs, sizeof wpa_crypto_funcs);
    return 0;
}
