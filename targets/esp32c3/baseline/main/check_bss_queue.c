/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "check_bss_queue.h"

#include <inttypes.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>

#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "scan_queue_abi.h"

extern int check_bss_queue_retail(const uint8_t *bssid);

static _Atomic uint32_t calls;

int check_bss_queue(const uint8_t *bssid)
{
    atomic_fetch_add_explicit(&calls, 1, memory_order_relaxed);
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    int found = find_bss_locked(bssid) != NULL;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return found;
}

uint32_t check_bss_queue_call_count(void)
{
    return atomic_load_explicit(&calls, memory_order_relaxed);
}

static bool verify_lookup(const char *name, const uint8_t *bssid, int expected)
{
    TaskHandle_t self = xTaskGetCurrentTaskHandle();
    int retail = check_bss_queue_retail(bssid);
    bool retail_unlocked = xSemaphoreGetMutexHolder(g_wifi_global_lock) != self;
    int replacement = check_bss_queue(bssid);
    bool replacement_unlocked = xSemaphoreGetMutexHolder(g_wifi_global_lock) != self;
    bool pass = retail == expected && replacement == expected &&
                retail_unlocked && replacement_unlocked;
    printf("BSS ABI %s case=%s retail=%d replacement=%d unlocked=%u/%u\n",
           pass ? "PASS" : "FAIL", name, retail, replacement, retail_unlocked, replacement_unlocked);
    return pass;
}

bool check_bss_queue_self_test(bool populated, bool require_later)
{
    const uint8_t absent[BSSID_BYTES] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    uint8_t first[BSSID_BYTES];
    uint8_t later[BSSID_BYTES];
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    const uint8_t *head = load_pointer(g_ic + QUEUE_HEAD_OFFSET);
    const uint8_t *next = head != NULL ? load_pointer(head) : NULL;
    bool empty = head == NULL;
    bool has_two_entries = next != NULL;
    if (!empty) {
        memcpy(first, head + ENTRY_BSSID_OFFSET, sizeof(first));
    }
    if (has_two_entries) {
        memcpy(later, next + ENTRY_BSSID_OFFSET, sizeof(later));
    }
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);

    if (!populated && empty) {
        return verify_lookup("empty", absent, 0);
    }
    if (populated && !empty) {
        bool distinct_later = has_two_entries && memcmp(first, later, BSSID_BYTES) != 0;
        if (require_later && !distinct_later) {
            puts("BSS ABI FAIL expected at least two distinct entries in scan queue");
            return false;
        }
        bool first_ok = verify_lookup("first-hit", first, 1);
        bool later_ok = !distinct_later || verify_lookup("later-hit", later, 1);
        bool miss_ok = verify_lookup("miss", absent, 0);
        return first_ok && later_ok && miss_ok;
    }
    printf("BSS ABI FAIL expected %s scan queue\n", populated ? "populated" : "empty");
    return false;
}
