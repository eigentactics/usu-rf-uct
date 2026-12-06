/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "rate_helpers/net80211/wifi_defs.h"

extern uint8_t g_ic[];
extern uint16_t scannum;
extern uint8_t *g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern uint16_t scan_get_apnum(void);
extern int wifi_copy_ap_record(void *, const void *);
extern void free_bss_info(void *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef void (*mutex_callback)(void *);

enum {
    COUNT_ARG_OFFSET = 12,
    LIST_ARG_OFFSET = 20,
    LOCK_CALLBACK_OFFSET = 84,
    UNLOCK_CALLBACK_OFFSET = 88,
    SCAN_HEAD_OFFSET = 304,
    SCAN_TAIL_OFFSET = 308,
    AP_RECORD_SIZE = 92
};

/* Copy pointer representations without aliasing the opaque firmware storage. */
static void copy_bytes(void *dst, const void *src, size_t size)
{
    unsigned char *out = dst;
    const unsigned char *in = src;

    for (size_t i = 0; i < size; ++i)
        out[i] = in[i];
}

int wifi_get_ap_list_process(const void *arg)
{
    const unsigned char *args = arg;
    uint16_t *count;
    unsigned char *records;

    copy_bytes(&count, args + COUNT_ARG_OFFSET, sizeof count);
    copy_bytes(&records, args + LIST_ARG_OFFSET, sizeof records);
    uint16_t scan_num = scan_get_apnum();

    if (count == NULL || records == NULL) {
        wifi_log(1, 10, 5, "invalid param: number or ap_list is NULL");
        return ESP_ERR_INVALID_ARG;
    }

    if (scan_num == 0) {
        *count = 0;
        wifi_log(1, 10, 5, "scan number 0");
        return 0;
    }

    mutex_callback lock;
    const uint8_t *ops = g_osi_funcs_p;
    void *mutex = g_wifi_global_lock;
    copy_bytes(&lock, ops + LOCK_CALLBACK_OFFSET, sizeof lock);

    uint16_t expected = *count;
    *count = 0;
    lock(mutex);

    memset(records, 0, (size_t)expected * AP_RECORD_SIZE);

    uint16_t real_num = 0;
    void *head_slot = g_ic + SCAN_HEAD_OFFSET;

    for (;;) {
        void *entry;
        copy_bytes(&entry, head_slot, sizeof entry);
        if (entry == NULL)
            break;

        void *next;
        copy_bytes(&next, entry, sizeof next);
        copy_bytes(head_slot, &next, sizeof next);
        if (next == NULL)
            copy_bytes(g_ic + SCAN_TAIL_OFFSET, &head_slot, sizeof head_slot);

        if (real_num < expected)
            (void)wifi_copy_ap_record(
                records + (size_t)real_num * AP_RECORD_SIZE, entry);

        real_num = (uint16_t)(real_num + 1);
        free_bss_info(entry);
    }

    scannum = 0;

    mutex_callback unlock;
    ops = g_osi_funcs_p;
    mutex = g_wifi_global_lock;
    copy_bytes(&unlock, ops + UNLOCK_CALLBACK_OFFSET, sizeof unlock);
    unlock(mutex);

    *count = real_num < expected ? real_num : expected;
    wifi_log(1, 10, 5, "real_num=%d, expected_num=%d, scan_num=%d\n",
             (int)real_num, (int)expected, (int)scan_num);
    return 0;
}
