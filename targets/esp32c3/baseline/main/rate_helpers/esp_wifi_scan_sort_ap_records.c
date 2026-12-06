/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern void **ieee80211_api_sort_bss;
extern void **s_mesh_sort_bss;
extern uint16_t s_mesh_sort_num;

extern uint16_t scan_get_apnum(void);
extern void wifi_log(int, int, int, const char *, ...);

typedef void *pointer_word __attribute__((__may_alias__));
typedef void *(*osi_malloc_fn)(size_t);
typedef void (*osi_lock_fn)(void *);

static unsigned ap_sort_key(const uint8_t *info, uint32_t topology)
{
    if (info == NULL)
        return 0;

    if (topology == 0)
        return info[15];

    return (unsigned)info[60] | ((unsigned)info[61] << 8);
}

int esp_wifi_scan_sort_ap_records(void)
{
    uint16_t ap_count = scan_get_apnum();
    uint32_t topology = *(const volatile uint32_t *)&g_mesh_topology;

    if (ap_count == 0) {
        wifi_log(1, 10, 2, "scan number is 0");
        return 0;
    }

    osi_malloc_fn alloc = (osi_malloc_fn)g_osi_funcs_p[360 / 4];
    void **records = alloc((size_t)ap_count * sizeof(*records));
    ieee80211_api_sort_bss = records;

    if (records == NULL) {
        wifi_log(1, 2, 2, "no memory");
        return 257;
    }

    s_mesh_sort_bss = records;
    ((osi_lock_fn)g_osi_funcs_p[84 / 4])(g_wifi_global_lock);
    records = ieee80211_api_sort_bss;

    pointer_word *head = (pointer_word *)(g_ic + 304);
    pointer_word *tail = (pointer_word *)(g_ic + 308);
    uint16_t count = 0;

    while (*head != NULL) {
        uint8_t *node = *head;
        void *next = *(pointer_word *)node;
        *head = next;
        if (next == NULL)
            *tail = head;

        uint16_t i;
        for (i = 0; i < count; ++i) {
            const uint8_t *current = records[i];
            const uint8_t *new_info = *(const pointer_word *)(node + 52);
            const uint8_t *old_info = *(const pointer_word *)(current + 52);

            if (ap_sort_key(old_info, topology) <
                ap_sort_key(new_info, topology)) {
                memmove(records + i + 1, records + i,
                        (size_t)(count - i) * sizeof(*records));
                break;
            }
        }

        records[i] = node;
        ++count;
    }

    ((osi_lock_fn)g_osi_funcs_p[88 / 4])(g_wifi_global_lock);
    s_mesh_sort_num = count;
    return 0;
}
