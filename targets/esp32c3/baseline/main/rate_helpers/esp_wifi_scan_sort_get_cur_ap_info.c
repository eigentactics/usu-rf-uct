/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern void **s_mesh_sort_bss;
extern uint16_t s_mesh_sort_num;
extern uint16_t s_mesh_fetch_num;
extern int wifi_init_completed(void);

typedef void (*wifi_lock_fn)(void *);

static uint32_t load_ap_word(const uint8_t *address)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

int esp_wifi_scan_sort_get_cur_ap_info(uint32_t type, uint32_t *out)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[0x1e9] <= 1)
        return 0x3002;
    if (out == 0)
        return 258;

    void *lock_arg = g_wifi_global_lock;
    wifi_lock_fn lock = (wifi_lock_fn)g_osi_funcs_p[84 / 4];
    *out = 0;
    lock(lock_arg);

    void **sorted = s_mesh_sort_bss;
    const uint8_t *entry = 0;
    if (sorted == 0)
        s_mesh_sort_num = 0;
    else
        entry = sorted[s_mesh_fetch_num];

    void *unlock_arg = g_wifi_global_lock;
    wifi_lock_fn unlock = (wifi_lock_fn)g_osi_funcs_p[88 / 4];
    unlock(unlock_arg);

    if (entry == 0)
        return -1;

    switch (type) {
    case 1:
    case 9:
    case 16:
    case 24:
        if (load_ap_word(entry + 52) != 0)
            *out = (type == 1 || type == 9) ? 58u : 62u;
        if ((type == 9 || type == 24) && load_ap_word(entry + 56) != 0)
            *out += 13u;
        break;
    case 8:
        if (load_ap_word(entry + 56) != 0)
            *out = 13u;
        break;
    default:
        break;
    }

    return 0;
}
