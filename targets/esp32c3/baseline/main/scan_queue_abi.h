/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "esp_private/wifi_os_adapter.h"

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
