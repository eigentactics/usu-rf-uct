/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/input.h"

/* Keep the unsized byte view used by the retail-like -Os schedule. */
extern uint8_t ieee80211_parse_wapi_ic_bytes[] __asm__("g_ic");
#undef NET80211_IC_BYTES
#define NET80211_IC_BYTES ieee80211_parse_wapi_ic_bytes

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef int (*wapi_parse_fn)(uint8_t *, uint8_t, void *);
typedef void (*wapi_notify_fn)(uint8_t *, unsigned int);

/* Load a native pointer word from the pinned little-endian ILP32 layout. */
static uintptr_t load_pointer_word(const uint8_t *p)
{
    return (uintptr_t)p[0]
         | ((uintptr_t)p[1] << 8)
         | ((uintptr_t)p[2] << 16)
         | ((uintptr_t)p[3] << 24);
}

int ieee80211_parse_wapi(uint8_t *input)
{
    uint8_t *ie = (uint8_t *)load_pointer_word(
        input + NET80211_PROFILE_OFFSET(wapi_ie));
    if (ie == NULL)
        return 0;

    unsigned int len = ie[1];
    if (len <= 19)
        return 0;

    const uint8_t *ops = (const uint8_t *)load_pointer_word(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(wapi_cb));
    wapi_parse_fn parse = ops
        ? (wapi_parse_fn)load_pointer_word(ops + 4)
        : (wapi_parse_fn)0;

    if (!parse) {
        /* The supplied disassembly does not contain .LANCHOR55's text.
           Replace this placeholder with that literal for exact log output. */
        wifi_log(1, 128, 2, "wapi parse: WTF no func pointer defined!");
        return 0;
    }

    len += 2;
    uint32_t parsed[7];
    if (parse(ie, (uint8_t)len, parsed) != 0)
        return 0;

    ops = (const uint8_t *)load_pointer_word(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(wapi_cb));
    if (ops) {
        wapi_notify_fn notify = (wapi_notify_fn)load_pointer_word(ops + 12);
        if (notify)
            notify((uint8_t *)load_pointer_word(
                       input + NET80211_PROFILE_OFFSET(wapi_ie)), len);
    }

    uint32_t mode = parsed[3];
    NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.group_cipher)] = 10;
    NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.pairwise_cipher)] = 10;
    NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.dot11_authmode)] = 7;

    if (mode == 0x1000) {
        NET80211_IC_BYTES[NET80211_IC_OFFSET(sta_security.authmode)] = 11;
        input[NET80211_PROFILE_OFFSET(authmode)] = 8;
    }

    return 1;
}
