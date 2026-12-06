/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

typedef struct HostAddress {
    uint32_t address[4];
    uint8_t zone;
    uint8_t zone_padding[3];
    uint8_t type;
    uint8_t type_padding[3];
    struct HostAddress *next;
} HostAddress;

typedef struct {
    const char *key;
    const uint8_t *value;
    uint16_t value_size;
} DnsTxtEntry;

typedef struct {
    char *key;
    char *value;
} MdnsTxtItem;

typedef struct {
    uint32_t opaque[22];
} DnsTxtIterator;

/* Keep the explicit calls to these libc symbols on the pinned target. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern size_t strnlen(const char *, size_t);

extern const char *otSrpServerHostGetFullName(const void *);
extern const uint8_t (*otSrpServerHostGetAddresses(const void *, uint8_t *))[16];
extern const void *otSrpServerHostGetNextService(const void *, const void *);
extern const char *otSrpServerServiceGetInstanceName(const void *);
extern bool otSrpServerServiceIsDeleted(const void *);
extern const uint8_t *otSrpServerServiceGetTxtData(const void *, uint16_t *);
extern uint16_t otSrpServerServiceGetPort(const void *);
extern uint16_t otSrpServerServiceGetNumberOfSubTypes(const void *);
extern const char *otSrpServerServiceGetSubTypeServiceNameAt(const void *, uint16_t);
extern void otDnsInitTxtEntryIterator(DnsTxtIterator *, const uint8_t *, uint16_t);
extern uint32_t otDnsGetNextTxtEntry(DnsTxtIterator *, DnsTxtEntry *);

extern void *esp_openthread_get_instance(void);
/* The original returns the value left in a0 by this final call. */
extern uint32_t otSrpServerHandleServiceUpdateResult(void *, uint32_t, uint32_t);
extern void esp_openthread_task_switching_lock_release(void);
extern void esp_openthread_task_switching_lock_acquire(uint32_t);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);
extern const char *ip6addr_ntoa(const void *);
extern uint32_t convert_to_ot_srp_error_code(int32_t);
extern void free_subtype_list(char **, uint16_t);

extern int32_t mdns_hostname_get(char *);
extern bool mdns_hostname_exists(const char *);
extern int32_t mdns_delegate_hostname_add(const char *, const HostAddress *);
extern int32_t mdns_delegate_hostname_set_address(const char *, const HostAddress *);
extern bool mdns_service_exists_with_instance(const char *, const char *,
                                              const char *, const char *);
extern int32_t mdns_service_remove_for_host(const char *, const char *,
                                            const char *, const char *);
extern int32_t mdns_service_port_set_for_host(const char *, const char *,
                                              const char *, const char *, uint16_t);
extern int32_t mdns_service_txt_set_for_host(const char *, const char *,
                                             const char *, const char *,
                                             MdnsTxtItem *, uint8_t);
extern int32_t mdns_service_add_for_host(const char *, const char *,
                                         const char *, const char *, uint16_t,
                                         MdnsTxtItem *, size_t);
extern int32_t mdns_service_subtype_update_multiple_items_for_host(
    const char *, const char *, const char *, const char *, char **, uint8_t);

static inline __attribute__((always_inline))
void split_hostname(const char *name, char *label)
{
    const char *dot = strchr(name, '.');
    size_t length = (uintptr_t)dot - (uintptr_t)name;
    if (length > 64)
        length = 64;
    strncpy(label, name, length);
    label[length] = '\0';
}

uint32_t handle_host_update(uint32_t update_id, uint32_t host_word)
{
    const void *host = (const void *)(uintptr_t)host_word;
    const char *const tag = "OPENTHREAD"; /* Retail .LC0, kept in s1. */
    char hostname[65];
    char local_hostname[65];
    HostAddress *head = NULL;
    uint8_t address_count;
    uint32_t result = 0;

    const char *full_name = otSrpServerHostGetFullName(host);
    split_hostname(full_name, hostname);
    esp_log(3, tag, "I (%lu) %s: update host %s\n", esp_log_timestamp(), tag, hostname); /* .LC1 */

    esp_openthread_task_switching_lock_release();
    int32_t hostname_status = mdns_hostname_get(local_hostname);
    bool hostname_exists = mdns_hostname_exists(hostname);
    esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    const uint8_t (*addresses)[16] =
        otSrpServerHostGetAddresses(host, &address_count);
    for (unsigned i = 0; i < address_count; ++i) {
        HostAddress *node = malloc(28);
        if (node == NULL) {
            result = 3;
            goto free_addresses;
        }
        node->type = 6;
        call_memcpy(node->address, addresses[i], 16);
        node->zone = 0;
        node->next = head;
        head = node;
    }

    /* Retail picks the text by mdns_hostname_exists(): .LC3/.LC2 for a known host
       (0x8b0, 0x104), .LC4/.LC5 for a new one (0x1ca, 0x8de). */
    if (head == NULL) {
        esp_log(3, tag, hostname_exists ? "I (%lu) %s: Set addr of host to NULL\n"
                                        : "I (%lu) %s: Add a new host without an addr\n",
                esp_log_timestamp(), tag);
    } else {
        for (HostAddress *node = head; node != NULL; node = node->next) {
            uint32_t timestamp = esp_log_timestamp();
            const char *address_text = ip6addr_ntoa(node);
            esp_log(3, tag, hostname_exists ? "I (%lu) %s: Set addr of host to %s\n"
                                            : "I (%lu) %s: Add a new host, addr %s\n",
                    timestamp, tag, address_text);
        }
    }

    if (hostname_status == 0 && strcasecmp(local_hostname, hostname) == 0) {
        result = 29;
    } else {
        esp_openthread_task_switching_lock_release();
        int32_t error;
        if (hostname_exists)
            error = mdns_delegate_hostname_set_address(hostname, head);
        else
            error = mdns_delegate_hostname_add(hostname, head);
        result = convert_to_ot_srp_error_code(error);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    }

free_addresses:
    while (head != NULL) {
        HostAddress *next = head->next;
        free(head);
        head = next;
    }
    if (result != 0)
        goto report;

    const void *service = NULL;
    while ((service = otSrpServerHostGetNextService(host, service)) != NULL) {
        char instance[65];
        char service_type[65];
        char protocol[6];
        DnsTxtIterator iterator;
        DnsTxtEntry entry;

        const char *name = otSrpServerServiceGetInstanceName(service);
        call_memset(instance, 0, 65);
        call_memset(service_type, 0, 65);
        for (unsigned i = 0; i < 6; ++i)
            protocol[i] = '\0';

        const char *first_dot = strchr(name, '.');
        const char *type_start = first_dot + 1;
        const char *second_dot = strchr(type_start, '.');
        const char *protocol_start = second_dot + 1;
        const char *third_dot = strchr(protocol_start, '.');
        size_t instance_length = (uintptr_t)first_dot - (uintptr_t)name;
        size_t type_length = (uintptr_t)second_dot - (uintptr_t)type_start;
        size_t protocol_length = (uintptr_t)third_dot - (uintptr_t)protocol_start;

        if (instance_length > 64)
            instance_length = 64;
        if (type_length > 64)
            type_length = 64;
        if (protocol_length > 5)
            protocol_length = 5;

        strncpy(instance, name, instance_length);
        instance[instance_length] = '\0';
        strncpy(service_type, type_start, type_length);
        service_type[type_length] = '\0';
        strncpy(protocol, protocol_start, protocol_length);
        protocol[protocol_length] = '\0';

        esp_log(3, tag, "I (%lu) %s: Service %s.%s.%s\n", esp_log_timestamp(), tag, /* .LC6 */
                instance, service_type, protocol);

        esp_openthread_task_switching_lock_release();
        bool service_exists = mdns_service_exists_with_instance(
            instance, service_type, protocol, hostname);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);

        if (otSrpServerServiceIsDeleted(service)) {
            if (otSrpServerServiceIsDeleted(service)) {
                esp_openthread_task_switching_lock_release();
                int32_t error = mdns_service_remove_for_host(
                    instance, service_type, protocol, hostname);
                esp_openthread_task_switching_lock_acquire(UINT32_MAX);

                if (error == 261) {
                    esp_log(2, tag, "W (%lu) %s: Failed to find service: %s.%s.%s.%s\n", /* .LC17 */
                            esp_log_timestamp(), tag,
                            hostname, instance, protocol, service_type);
                } else if (error != 0) {
                    result = 1;
                    goto report;
                }
            }
            continue;
        }

        uint16_t txt_length = 0;
        const uint8_t *txt_data = otSrpServerServiceGetTxtData(service, &txt_length);
        otDnsInitTxtEntryIterator(&iterator, txt_data, txt_length);

        uint8_t capacity = 0;
        while (otDnsGetNextTxtEntry(&iterator, &entry) == 0)
            ++capacity;

        MdnsTxtItem *items = NULL;
        uint8_t item_count = 0;
        if (capacity != 0) {
            size_t bytes = (size_t)capacity * 8;
            items = malloc(bytes);
            if (items == NULL) {
                result = 3;
                goto report;
            }
            call_memset(items, 0, bytes);
            otDnsInitTxtEntryIterator(&iterator, txt_data, txt_length);

            size_t used = 0;
            while (otDnsGetNextTxtEntry(&iterator, &entry) == 0) {
                char *key = malloc(65);
                char *value = malloc(65);
                const char *entry_key = entry.key;

                if (entry_key == NULL) {
                    const char *raw = (const char *)entry.value;
                    uint16_t length = entry.value_size;
                    uint16_t separator = 0;
                    do {
                        if (raw[separator] == '=')
                            break;
                        ++separator;
                    } while (separator != length);

                    if (separator == length ||
                        (uint16_t)(separator - 1) > 63)
                        goto discard_item;

                    strncpy(key, raw, separator);
                    key[separator] = '\0';
                    items[used].key = key;

                    if ((uint16_t)(length - separator - 2) > 63)
                        goto discard_item;

                    uint16_t value_length = (uint16_t)(length - separator - 1);
                    strncpy(value, raw + separator + 1, value_length);
                    value[value_length] = '\0';
                    items[used].value = value;
                } else {
                    if (key == NULL || strnlen(entry_key, 65) > 64)
                        goto discard_item;

                    strncpy(key, entry_key, 64);
                    key[64] = '\0';
                    items[used].key = key;

                    if (value == NULL || entry.value_size > 64)
                        goto discard_item;

                    if (entry.value != NULL) {
                        uint16_t value_length = entry.value_size;
                        strncpy(value, (const char *)entry.value, value_length);
                        items[used].value = value;
                        value[value_length] = '\0';
                    } else {
                        items[used].value = NULL;
                    }
                }
                ++used;
                continue;

discard_item:
                free(key);
                free(value);
            }

            item_count = (uint8_t)used;
            if (used == 0) {
                free(items);
                items = NULL;
            }
        }

        uint16_t port = otSrpServerServiceGetPort(service);
        esp_openthread_task_switching_lock_release();

        int32_t error;
        if (service_exists) {
            esp_log(3, tag, "I (%lu) %s: Update service\n", esp_log_timestamp(), tag); /* .LC8 */
            error = mdns_service_port_set_for_host(
                instance, service_type, protocol, hostname, port);
            if (error != 0) {
                esp_log(1, tag, "E (%lu) %s: Failed to add or update service port\n", /* .LC9 */
                        esp_log_timestamp(), tag);
            } else {
                error = mdns_service_txt_set_for_host(
                    instance, service_type, protocol, hostname, items, item_count);
                if (error != 0)
                    esp_log(1, tag, "E (%lu) %s: Failed to add or update service txt\n", /* .LC10 */
                            esp_log_timestamp(), tag);
            }
        } else {
            esp_log(3, tag, "I (%lu) %s: Add new service\n", esp_log_timestamp(), tag); /* .LC7 */
            error = mdns_service_add_for_host(
                instance, service_type, protocol, hostname, port, items, item_count);
        }

        esp_openthread_task_switching_lock_acquire(UINT32_MAX);

        if (items != NULL) {
            for (unsigned i = 0; i < item_count; ++i) {
                if (items[i].key != NULL)
                    free(items[i].key);
                if (items[i].value != NULL)
                    free(items[i].value);
            }
            free(items);
        }
        if (error != 0) {
            esp_log(1, tag, "E (%lu) %s: Failed to add or update service\n", /* .LC11 */
                    esp_log_timestamp(), tag);
            result = convert_to_ot_srp_error_code(error);
            goto report;
        }

        uint16_t subtype_count = otSrpServerServiceGetNumberOfSubTypes(service);
        size_t subtype_bytes = (size_t)subtype_count * 4;
        char **subtypes = malloc(subtype_bytes);
        call_memset(subtypes, 0, subtype_bytes);

        for (uint16_t i = 0; i < subtype_count; ++i) {
            const char *subtype =
                otSrpServerServiceGetSubTypeServiceNameAt(service, i);
            char *label;
            if (subtype == NULL) {
                /* Retail: .LC12 with __FUNCTION__.0 "alloc_subtype_list" (inlined). */
                esp_log(1, tag, "E (%lu) %s: %s(%d): Failed to get service subtype\n",
                        esp_log_timestamp(), tag, "alloc_subtype_list", 235);
                goto subtype_failure;
            }
            label = malloc(65);
            if (label == NULL) {
                esp_log(1, tag, "E (%lu) %s: %s(%d): No memory for a new subtype entry\n", /* .LC13 */
                        esp_log_timestamp(), tag, "alloc_subtype_list", 238);
                goto subtype_failure;
            }
            split_hostname(subtype, label);
            subtypes[i] = label;
        }

        esp_openthread_task_switching_lock_release();
        error = mdns_service_subtype_update_multiple_items_for_host(
            instance, service_type, protocol, hostname, subtypes,
            (uint8_t)subtype_count);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);

        for (unsigned i = 0; i < subtype_count; ++i) {
            uint32_t timestamp = esp_log_timestamp();
            esp_log(3, tag, "I (%lu) %s: Update subtype: %s\n", timestamp, tag, subtypes[i]); /* .LC15 */
        }
        free_subtype_list(subtypes, subtype_count);
        if (error != 0) {
            esp_log(1, tag, "E (%lu) %s: Failed to update service subtype\n", /* .LC16 */
                    esp_log_timestamp(), tag);
            result = convert_to_ot_srp_error_code(error);
            goto report;
        }
        continue;

subtype_failure:
        free_subtype_list(subtypes, subtype_count);
        esp_log(1, tag, "E (%lu) %s: Failed to allocate subtype list\n", esp_log_timestamp(), tag); /* .LC14 */
        result = 1;
        goto report;
    }

report:
    return otSrpServerHandleServiceUpdateResult(
        esp_openthread_get_instance(), update_id, result);
}
