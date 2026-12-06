/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern uint8_t s_wpa2_start;
extern void wifi_log(int, int, int, const char *, ...);

int wifi_wpa2_ent_enable_process(void *request)
{
    const unsigned char *entry;
    memcpy(&entry, (const unsigned char *)request + 12, sizeof entry);

    if (entry != NULL) {
        int (*enable)(void *);
        memcpy(&enable, entry, sizeof enable);

        if (enable != NULL) {
            void *arg;
            memcpy(&arg, entry + 4, sizeof arg);
            s_wpa2_start = 1;
            return enable(arg);
        }
    }

    wifi_log(1, 2, 1, "wpa2 ent enable, invalid param(%p)", (const void *)entry);
    return ESP_ERR_INVALID_ARG;
}
