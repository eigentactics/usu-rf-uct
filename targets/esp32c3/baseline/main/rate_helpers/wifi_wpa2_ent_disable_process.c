/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern uint8_t s_wpa2_start;
extern void wifi_log(int, int, int, const char *, ...);

int wifi_wpa2_ent_disable_process(void *request)
{
    typedef int (*disable_callback_t)(void *);
    const unsigned char *entry;

    memcpy(&entry, (const unsigned char *)request + 12, sizeof entry);
    if (entry != NULL) {
        disable_callback_t callback;
        memcpy(&callback, entry, sizeof callback);
        if (callback != NULL) {
            void *arg;
            memcpy(&arg, entry + 4, sizeof arg);
            s_wpa2_start = 0;
            return callback(arg);
        }
    }

    wifi_log(1, 2, 1, "wpa2 ent enable, invalid param(%p)", (const void *)entry);
    return ESP_ERR_INVALID_ARG;
}
