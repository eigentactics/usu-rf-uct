/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "scan_getter.h"

#include "esp_wifi_types.h"
#include "scan_queue_abi.h"

extern esp_err_t wifi_copy_ap_record(wifi_ap_record_t *record, const uint8_t *entry);
extern void free_bss_info(void *entry);

enum {
    IOCTL_RECORD_POINTER_OFFSET = 20,
    QUEUE_TAIL_OFFSET = QUEUE_HEAD_OFFSET + sizeof(void *),
};

esp_err_t wifi_get_ap_record_process(const void *request)
{
    wifi_ap_record_t *record;
    memcpy(&record, (const uint8_t *)request + IOCTL_RECORD_POINTER_OFFSET, sizeof(record));

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    uint8_t *head_slot = g_ic + QUEUE_HEAD_OFFSET;
    uint8_t *head;
    memcpy(&head, head_slot, sizeof(head));
    if (head == NULL) {
        g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
        return ESP_FAIL;
    }

    const uint8_t *next = load_pointer(head);
    memcpy(head_slot, &next, sizeof(next));
    if (next == NULL) {
        // The tail points to the link where the next insertion should write.
        memcpy(g_ic + QUEUE_TAIL_OFFSET, &head_slot, sizeof(head_slot));
    }
    if (record != NULL) {
        wifi_copy_ap_record(record, head);
    }
    free_bss_info(head);
    --scannum;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    return ESP_OK;
}
