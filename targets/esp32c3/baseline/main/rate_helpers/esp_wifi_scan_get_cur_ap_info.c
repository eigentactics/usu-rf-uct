/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/scan.h"

extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern int wifi_init_completed(void);

typedef void (*wifi_lock_fn)(void *);

static uint32_t load_u32(const void *src)
{
    uint32_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

int esp_wifi_scan_get_cur_ap_info(uint32_t selector, uint32_t *out)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic.init_state <= 1)
        return 0x3002;

    volatile uint32_t *result = out;
    if (result != 0)
        *result = 0;

    ((wifi_lock_fn)g_osi_funcs_p[84 / 4])(g_wifi_global_lock);
    uint32_t ap_addr = load_u32(&g_ic.scan_ap_list.first);
    ((wifi_lock_fn)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);

    if (ap_addr == 0)
        return -1;

    if (result == 0)
        return 0;

    const struct net80211_scan_bss *ap =
        (const struct net80211_scan_bss *)(uintptr_t)ap_addr;

    switch (selector) {
    case 1:
    case 16:
        if (load_u32(&ap->mesh_ie) != 0)
            *result = selector == 1 ? 58u : 62u;
        break;

    case 8:
        if (load_u32(&ap->mesh_assoc_ie) != 0)
            *result = 13;
        break;

    case 9:
    case 24:
        if (load_u32(&ap->mesh_ie) != 0)
            *result = selector == 9 ? 58u : 62u;
        if (load_u32(&ap->mesh_assoc_ie) != 0)
            *result += 13u;
        break;
    }

    return 0;
}
