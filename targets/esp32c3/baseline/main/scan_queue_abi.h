/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#if __has_include("esp_private/wifi_os_adapter.h")
#include "esp_private/wifi_os_adapter.h"
#else
/*
 * Standalone build (the RV32 oracle compiles a body with no include path): the three OSI
 * slots these bodies call, at the offsets the _Static_asserts below and in free_bss_info.c pin
 * for both builds. ESP-IDF declares them before any target-conditional member.
 * tools/test_scan_queue_abi.py checks that both builds give the same .text bytes.
 */
typedef struct {
    uint8_t reserved_0[84];
    int32_t (*_mutex_lock)(void *mutex);
    int32_t (*_mutex_unlock)(void *mutex);
    uint8_t reserved_92[84];
    void (*_free)(void *p);
} wifi_osi_funcs_t;
#endif

enum { QUEUE_HEAD_OFFSET = 0x130, ENTRY_BSSID_OFFSET = 4, BSSID_BYTES = 6, BSS_NODE_SIZE = 96 };

extern uint8_t g_ic[];
extern uint16_t scannum;
extern void *g_wifi_global_lock;
extern const wifi_osi_funcs_t *g_osi_funcs_p;

_Static_assert(sizeof(void *) == ENTRY_BSSID_OFFSET, "C3 scan queue pointer size");
_Static_assert(offsetof(wifi_osi_funcs_t, _mutex_lock) == 84, "C3 Wi-Fi lock ABI");
_Static_assert(offsetof(wifi_osi_funcs_t, _mutex_unlock) == 88, "C3 Wi-Fi unlock ABI");

static inline const uint8_t *load_pointer(const uint8_t *field)
{
    const uint8_t *value;
    memcpy(&value, field, sizeof(value));
    return value;
}

// Hold the global Wi-Fi mutex while accessing the returned entry.
static inline const uint8_t *find_bss_locked(const uint8_t *bssid)
{
    const uint8_t *entry = load_pointer(g_ic + QUEUE_HEAD_OFFSET);
    while (entry != NULL && memcmp(entry + ENTRY_BSSID_OFFSET, bssid, BSSID_BYTES) != 0) {
        entry = load_pointer(entry);
    }
    return entry;
}
