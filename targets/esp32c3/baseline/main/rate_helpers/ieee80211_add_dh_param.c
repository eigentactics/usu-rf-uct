/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/wpa_funcs.h"

extern uint8_t dh_ic[] __asm__("g_ic");
extern uint8_t len_dh_ie;
extern void wifi_log(int, int, int, const char *, ...);

typedef const uint8_t *(*dh_lookup_fn)(int);
typedef const uint8_t *dh_table_ptr __attribute__((__may_alias__));
typedef dh_lookup_fn dh_lookup_slot __attribute__((__may_alias__));

extern void *dh_copy(void *, const void *, size_t) __asm__("memcpy");

uint8_t *ieee80211_add_dh_param(uint8_t *dst)
{
    const uint8_t *table =
        *(const dh_table_ptr *)(dh_ic + offsetof(struct ieee80211com, wpa_cb));
    dh_lookup_fn lookup =
        *(const dh_lookup_slot *)(table + offsetof(struct wpa_funcs, owe_build_dhie));
    const uint8_t *param = lookup(19);   /* group 19, NIST P-256 */

    if (param == NULL) {
        wifi_log(1, 512, 1, "Error in constructing dh ie for OWE");
        return dst;
    }

    dh_copy(dst, param, len_dh_ie);
    return dst + len_dh_ie;
}
