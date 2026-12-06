/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t data[256];
    uint16_t length;
} meshcop_txt_data_t;

_Static_assert(offsetof(meshcop_txt_data_t, length) == 256,
               "Unexpected MeshCoP TXT length offset");

extern void *esp_openthread_get_instance(void);
extern int otBorderAgentGetMeshCoPServiceTxtData(void *instance,
                                               meshcop_txt_data_t *data);
extern void *alloc_txt_list_with_explicit_value_len(const uint8_t *data,
                                                   uint16_t length,
                                                   uint8_t *count);
extern void esp_openthread_task_switching_lock_release(void);
extern void esp_openthread_task_switching_lock_acquire(uint32_t timeout);
extern int mdns_service_txt_set_with_explicit_txt_item_value_len(
    const char *service, const char *proto, const void *items, size_t count);
extern int mdns_service_txt_item_set(const char *service, const char *proto,
                                     const char *key, const char *value);
extern uint32_t esp_log_timestamp(void);

/* RV32 ABI declarations: the original returns the final callee's a0. */
extern uint32_t esp_log(uint32_t level, const char *tag, const char *format, ...);
extern uint32_t free_txt_list_with_explicit_value_len(void *items, uint8_t count);

uint32_t update_meshcop_mdns(void)
{
    /* Retail .LC4 "_meshcop", .LC3 "_udp". */
    const char *const service = "_meshcop";
    const char *const proto = "_udp";
    _Alignas(4) meshcop_txt_data_t txt;
    uint8_t count;
    void *items;
    int log_line;

    if (otBorderAgentGetMeshCoPServiceTxtData(esp_openthread_get_instance(),
                                           &txt) != 0) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail: esp_log(1, .LC0 "OPENTHREAD", .LC1, timestamp, .LC0, __FUNCTION__, 43). */
        return esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to get Openthread MeshCop raw TXT data\n", timestamp, "OPENTHREAD", __func__, 43);
    }

    count = 0;
    items = alloc_txt_list_with_explicit_value_len(txt.data, txt.length, &count);
    if (items == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail: esp_log(1, .LC0 "OPENTHREAD", .LC2, timestamp, .LC0, __FUNCTION__, 49). */
        return esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to allocate TXT items array\n", timestamp, "OPENTHREAD", __func__, 49);
    }

    esp_openthread_task_switching_lock_release();

    if (mdns_service_txt_set_with_explicit_txt_item_value_len(
            service, proto, items, count) != 0) {
        log_line = 52;
    } else if (mdns_service_txt_item_set(service, proto, "mn", "BorderRouter") != 0) {
        /* Retail 0x122: .LC7 "mn", .LC6 "BorderRouter", then line 59 (.LC8). */
        log_line = 59;
    } else if (mdns_service_txt_item_set(service, proto, "vn", "OpenThread") != 0) {
        /* Retail 0x16c: .LC10 "vn", .LC9 "OpenThread", then line 61 (.LC11). */
        log_line = 61;
    } else {
        log_line = 0;
    }

    if (log_line != 0) {
        uint32_t timestamp = esp_log_timestamp();
        (void)esp_log(1, "OPENTHREAD", (log_line == 52 ? "E (%lu) %s: %s(%d): Failed to update Openthread MeshCop TXT data\n" : log_line == 59 ? "E (%lu) %s: %s(%d): Failed to set model name in meshcop mdns service\n" : "E (%lu) %s: %s(%d): Failed to set vendor name in meshcop mdns service\n"), timestamp, "OPENTHREAD", "update_meshcop_mdns", log_line);
    }

    esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    return free_txt_list_with_explicit_value_len(items, count);
}
