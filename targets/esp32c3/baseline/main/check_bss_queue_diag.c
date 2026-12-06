/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Board-only diagnostics retained when the function body comes from Rust. */
#include "check_bss_queue.h"
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "scan_queue_abi.h"

extern int check_bss_queue(const uint8_t *);
extern int check_bss_queue_retail(const uint8_t *);

static bool verify_lookup(const char *name, const uint8_t *bssid, int expected)
{
    TaskHandle_t self = xTaskGetCurrentTaskHandle();
    int retail = check_bss_queue_retail(bssid);
    bool retail_unlocked = xSemaphoreGetMutexHolder(g_wifi_global_lock) != self;
    int replacement = check_bss_queue(bssid);
    bool replacement_unlocked = xSemaphoreGetMutexHolder(g_wifi_global_lock) != self;
    bool pass = retail == expected && replacement == expected && retail_unlocked && replacement_unlocked;
    printf("BSS ABI %s case=%s retail=%d replacement=%d unlocked=%u/%u\n",
           pass ? "PASS" : "FAIL", name, retail, replacement, retail_unlocked, replacement_unlocked);
    return pass;
}

bool check_bss_queue_self_test(bool populated, bool require_later)
{
    const uint8_t absent[BSSID_BYTES] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    uint8_t first[BSSID_BYTES], later[BSSID_BYTES];
    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    const uint8_t *head = load_pointer(g_ic + QUEUE_HEAD_OFFSET);
    const uint8_t *next = head != NULL ? load_pointer(head) : NULL;
    bool empty = head == NULL, has_two_entries = next != NULL;
    if (!empty) memcpy(first, head + ENTRY_BSSID_OFFSET, sizeof(first));
    if (has_two_entries) memcpy(later, next + ENTRY_BSSID_OFFSET, sizeof(later));
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    if (!populated && empty) return verify_lookup("empty", absent, 0);
    if (populated && !empty) {
        bool distinct = has_two_entries && memcmp(first, later, BSSID_BYTES) != 0;
        if (require_later && !distinct) return false;
        return verify_lookup("first-hit", first, 1) &&
               (!distinct || verify_lookup("later-hit", later, 1)) &&
               verify_lookup("miss", absent, 0);
    }
    return false;
}
