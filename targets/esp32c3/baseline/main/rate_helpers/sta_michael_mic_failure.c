/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/wpa_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int sta_michael_mic_failure(uint8_t *addr, uint32_t arg1, uint32_t arg2)
{
    const struct wpa_funcs *wpa = g_ic.wpa_cb;

    if (wpa != NULL && wpa->wpa_michael_mic_failure != NULL) {
        /* Retail forwards all three argument registers to the hook. */
        int (*handler)(uint8_t *, uint32_t, uint32_t) =
            (int (*)(uint8_t *, uint32_t, uint32_t))(void *)wpa->wpa_michael_mic_failure;
        return handler(addr, arg1, arg2);
    }

    wifi_log(1u, 32u, 1u, "wpa michael mic failure cb empty");
    return -1;
}
