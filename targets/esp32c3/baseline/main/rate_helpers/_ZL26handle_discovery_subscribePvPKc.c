/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct mdns_search_once_s;
typedef struct mdns_search_once_s mdns_search_once_t;

extern uint8_t _ZL17s_pending_queries[];
extern void _ZL30handle_mdns_query_notificationP18mdns_search_once_s(
    mdns_search_once_t *);

extern mdns_search_once_t *mdns_query_async_new(
    const char *name, const char *service, const char *proto,
    uint16_t type, uint32_t timeout, uint8_t max_results,
    void (*notify)(mdns_search_once_t *));

extern void esp_openthread_task_switching_lock_release(void);
extern uint32_t esp_log_timestamp(void);
extern void otLogInfoPlat(const char *format, ...);

/* These aliases preserve the RV32 a0 value, including on the two
 * paths that tail-call a function with no C return value. */
extern uint32_t acquire_a0(uint32_t)
    __asm__("esp_openthread_task_switching_lock_acquire");
extern uint32_t free_a0(void *) __asm__("free");
extern uint32_t log_a0(int, const char *, const char *, ...)
    __asm__("esp_log");

/* Keep the library calls explicit even when compiling with builtins. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern char *call_strncpy(char *, const char *, size_t) __asm__("strncpy");
extern size_t call_strnlen(const char *, size_t) __asm__("strnlen");
extern char *call_strstr(const char *, const char *) __asm__("strstr");
extern char *call_strchr(const char *, int) __asm__("strchr");

typedef uint32_t word_at_offset __attribute__((__may_alias__));

enum {
    QUERY_SIZE = 1008,
    NAME_OFFSET = 768,
    SERVICE_OFFSET = 832,
    PROTO_OFFSET = 896,
    PRIMARY_OFFSET = 992,
    SECONDARY_OFFSET = 996,
    KIND_OFFSET = 1000,
    NEXT_OFFSET = 1004
};

static void copy_label(uint8_t *dest, const char *src)
{
    size_t len = call_strnlen(src, 64);
    call_memcpy(dest, src, len);
}

static uint32_t start_query(uint8_t *record, size_t offset,
                            const char *name, const char *service,
                            const char *proto, uint16_t type,
                            uint8_t max_results)
{
    mdns_search_once_t *search;
    uint32_t result;

    esp_openthread_task_switching_lock_release();
    search = mdns_query_async_new(
        name, service, proto, type, 3000, max_results,
        _ZL30handle_mdns_query_notificationP18mdns_search_once_s);
    result = acquire_a0(UINT32_MAX);
    *(word_at_offset *)(record + offset) = (uint32_t)(uintptr_t)search;
    return result;
}

uint32_t _ZL26handle_discovery_subscribePvPKc(uint32_t context,
                                            uint32_t full_name_address)
{
    const char *full_name = (const char *)(uintptr_t)full_name_address;
    char prefix[256];
    char name[130];
    char proto[65];
    char *domain;
    uint8_t *record;
    size_t len;
    int last;
    int dot;
    uint32_t result;
    uint32_t kind;
    volatile word_at_offset *head;
    uint32_t old_head;

    (void)context;

    /* The listing omits the literal bytes. The DNS suffix and transport
     * strings below are inferred for .LC4, .LC8, and .LC9. */
    domain = call_strstr(full_name, ".default.service.arpa.");
    if (domain == NULL)
        return 0;

    len = (size_t)(domain - full_name);
    if (len >= sizeof(prefix))
        return (uint32_t)(uintptr_t)domain;

    record = malloc(QUERY_SIZE);
    if (record == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail: esp_log(1, .LC0 "OPENTHREAD", .LC7, timestamp, .LC0). */
        return log_a0(1, "OPENTHREAD", "E (%lu) %s: Failed to create pending query\n", timestamp, "OPENTHREAD");
    }

    call_memset(record, 0, QUERY_SIZE);
    call_memcpy(prefix, full_name, len);
    prefix[len] = '\0';

    len = call_strnlen(prefix, sizeof(prefix));
    if (len == 0)
        return free_a0(record);

    last = (int)len - 1;
    if (prefix[last] == '.')
        --last;

    for (dot = last; dot >= 0 && prefix[dot] != '.'; --dot)
        ;

    if (dot <= 0) {
        call_strncpy(name, prefix, sizeof(name));
        proto[0] = '\0';
    } else {
        size_t proto_len = (size_t)(last - dot);

        if (proto_len > 64 || (size_t)dot >= sizeof(name))
            return free_a0(record);

        call_strncpy(name, prefix, (size_t)dot);
        name[dot] = '\0';
        call_strncpy(proto, prefix + dot + 1, proto_len);
        proto[proto_len] = '\0';
    }

    if (call_strstr(prefix, "._tcp") != NULL ||
        call_strstr(prefix, "._udp") != NULL) {
        char *separator;

        otLogInfoPlat("subscribe %s.%s", name, proto);
        separator = call_strchr(name, '.');
        if (separator == NULL) {
            copy_label(record + SERVICE_OFFSET, name);
            copy_label(record + PROTO_OFFSET, proto);
            result = start_query(record, PRIMARY_OFFSET,
                                 NULL, name, proto, 12, 5);
            kind = 0;
        } else {
            char *service = separator + 1;

            *separator = '\0';
            copy_label(record + NAME_OFFSET, name);
            copy_label(record + SERVICE_OFFSET, service);
            copy_label(record + PROTO_OFFSET, proto);
            start_query(record, PRIMARY_OFFSET,
                        name, service, proto, 33, 1);
            result = start_query(record, SECONDARY_OFFSET,
                                 name, service, proto, 16, 1);
            kind = 1;
        }
    } else {
        otLogInfoPlat("subscribe host %s", name);
        copy_label(record + NAME_OFFSET, name);
        result = start_query(record, SECONDARY_OFFSET,
                             name, NULL, NULL, 28, 1);
        kind = 2;
    }

    *(volatile word_at_offset *)(record + KIND_OFFSET) = kind;
    head = (volatile word_at_offset *)(_ZL17s_pending_queries + NEXT_OFFSET);
    old_head = *head;
    *head = (uint32_t)(uintptr_t)record;
    *(volatile word_at_offset *)(record + NEXT_OFFSET) = old_head;

    return result;
}
