/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>

extern uint8_t _ZL15s_mdns_event_fd[];
extern uint8_t _ZL17s_pending_queries[];
extern uint8_t _ZL25s_completed_searches_head[];
extern uint8_t _ZL25s_completed_searches_tail[];

extern bool esp_openthread_task_switching_lock_acquire(uint32_t);
extern void esp_openthread_task_switching_lock_release(void);
extern void *esp_openthread_get_instance(void);

extern bool mdns_query_async_get_results(void *, uint32_t, void **, uint8_t *);
extern void mdns_query_async_delete(void *);
extern int mdns_lookup_selfhosted_service(const char *, const char *,
                                          const char *, size_t, void **);
extern int mdns_hostname_get(char *);

extern void _ZL30mdns_query_results_free_lockedP13mdns_result_s(void *);
extern void _ZL22append_to_query_resultP15pending_query_tP13mdns_result_s(
    void *, void *);
extern void _ZL31free_addresses_in_pending_queryP15pending_query_t(void *);
extern void *_ZL29get_openthread_netif_ip6_addrv(void);
extern uint32_t _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(void *);
extern void *_ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s(void *);

extern void otDnssdQueryHandleDiscoveredServiceInstance(
    void *, const char *, const void *);
extern void otDnssdQueryHandleDiscoveredHost(void *, const char *, const void *);

/* Keep these as external calls even when the compiler recognizes the operation. */
extern void *call_memset(void *, int, size_t) __asm__("memset");
extern char *call_strchr(const char *, int) __asm__("strchr");
extern size_t call_strnlen(const char *, size_t) __asm__("strnlen");
extern int call_strncmp(const char *, const char *, size_t) __asm__("strncmp");
extern int call_snprintf(char *, size_t, const char *, ...) __asm__("snprintf");

typedef uint32_t abi_word __attribute__((__may_alias__));

enum {
    HOST_NAME = 256,
    LOOKUP_NAME = 768,
    SERVICE_TYPE = 832,
    SERVICE_PROTOCOL = 896,
    QUERY_RESULT = 960,
    HANDLE_0 = 992,
    HANDLE_1 = 996,
    QUERY_KIND = 1000,
    PENDING_NEXT = 1004
};

static inline uint32_t load_word(const void *base, size_t offset)
{
    return *(const abi_word *)((const uint8_t *)base + offset);
}

static inline void store_word(void *base, size_t offset, uint32_t value)
{
    *(abi_word *)((uint8_t *)base + offset) = value;
}

static inline void *load_pointer(const void *base, size_t offset)
{
    return (void *)(uintptr_t)load_word(base, offset);
}

static inline void store_pointer(void *base, size_t offset, const void *value)
{
    store_word(base, offset, (uint32_t)(uintptr_t)value);
}

static inline bool no_handles(const uint8_t *query)
{
    return load_word(query, HANDLE_0) == 0 &&
           load_word(query, HANDLE_1) == 0;
}

static void report_service(uint8_t *query)
{
    const char *name = load_pointer(query, QUERY_RESULT);
    const char *dot = call_strchr(name, '.');
    void *instance = esp_openthread_get_instance();

    otDnssdQueryHandleDiscoveredServiceInstance(
        instance, (const char *)((uintptr_t)dot + 1u), query + QUERY_RESULT);
}

static void process_browse(uint8_t *query, void *results)
{
    void *local = NULL;
    uint32_t count = 0;

    for (void *result = results; result != NULL;
         result = load_pointer(result, 0)) {
        _ZL22append_to_query_resultP15pending_query_tP13mdns_result_s(
            query, result);
        ++count;
        report_service(query);
        _ZL31free_addresses_in_pending_queryP15pending_query_t(query);
        call_memset(query + QUERY_RESULT, 0, 32);
    }

    esp_openthread_task_switching_lock_release();
    int status = mdns_lookup_selfhosted_service(
        NULL, (const char *)query + SERVICE_TYPE,
        (const char *)query + SERVICE_PROTOCOL, (size_t)(5u - count), &local);
    esp_openthread_task_switching_lock_acquire(UINT32_MAX);

    if (status != 0)
        return;

    for (void *result = local; result != NULL;
         result = load_pointer(result, 0)) {
        void *addresses = _ZL29get_openthread_netif_ip6_addrv();
        store_pointer(result, 48, addresses);
        _ZL22append_to_query_resultP15pending_query_tP13mdns_result_s(
            query, result);
        report_service(query);
        _ZL31free_addresses_in_pending_queryP15pending_query_t(query);
        call_memset(query + QUERY_RESULT, 0, 32);
    }

    if (local != NULL)
        _ZL30mdns_query_results_free_lockedP13mdns_result_s(local);
}

static void process_service(uint8_t *query, void *results)
{
    void *local = NULL;

    if (results != NULL) {
        _ZL22append_to_query_resultP15pending_query_tP13mdns_result_s(
            query, results);
    } else {
        esp_openthread_task_switching_lock_release();
        int status = mdns_lookup_selfhosted_service(
            (const char *)query + LOOKUP_NAME, (const char *)query + SERVICE_TYPE,
            (const char *)query + SERVICE_PROTOCOL, 1, &local);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);

        if (status == 0 && local != NULL) {
            void *result = local;
            void *addresses = _ZL29get_openthread_netif_ip6_addrv();
            store_pointer(result, 48, addresses);
            _ZL22append_to_query_resultP15pending_query_tP13mdns_result_s(
                query, local);
        }
    }

    if (no_handles(query)) {
        if (load_word(query, QUERY_RESULT) != 0)
            report_service(query);
        _ZL31free_addresses_in_pending_queryP15pending_query_t(query);
    }

    if (local != NULL)
        _ZL30mdns_query_results_free_lockedP13mdns_result_s(local);
}

static void process_host(uint8_t *query, void *results)
{
    if (results != NULL) {
        _ZL22append_to_query_resultP15pending_query_tP13mdns_result_s(
            query, results);
    } else {
        char hostname[64];

        call_memset(hostname, 0, sizeof hostname);
        esp_openthread_task_switching_lock_release();
        int status = mdns_hostname_get(hostname);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);

        if (status == 0 &&
            call_strncmp((const char *)query + LOOKUP_NAME, hostname,
                         call_strnlen(hostname, sizeof hostname)) == 0) {
            /* Retail: .LC5 "%s%s", .LC4 ".default.service.arpa.". */
            call_snprintf((char *)query + HOST_NAME, 256, "%s%s", hostname,
                          ".default.service.arpa.");

            void *addresses = _ZL29get_openthread_netif_ip6_addrv();
            uint32_t count =
                _ZL27get_mdns_num_ipv6_addressesP14mdns_ip_addr_s(addresses);
            query[QUERY_RESULT] = (uint8_t)count;
            store_word(query, QUERY_RESULT + 8, 120);
            if (count != 0) {
                void *array =
                    _ZL31convert_mdns_addresses_to_arrayP14mdns_ip_addr_s(
                        addresses);
                store_pointer(query, QUERY_RESULT + 4, array);
            }

            while (addresses != NULL) {
                void *next = load_pointer(addresses, 24);
                free(addresses);
                addresses = next;
            }
        }
    }

    if (no_handles(query)) {
        if (query[HOST_NAME] != 0) {
            void *instance = esp_openthread_get_instance();
            otDnssdQueryHandleDiscoveredHost(
                instance, (const char *)query + HOST_NAME, query + QUERY_RESULT);
        }
        _ZL31free_addresses_in_pending_queryP15pending_query_t(query);
    }
}

uint32_t _ZL26discovery_delegate_processP10otInstancePK33esp_openthread_mainloop_context_t(
    uint32_t instance, uint32_t context)
{
    (void)instance;
    uint32_t fd = load_word(_ZL15s_mdns_event_fd, 0);
    if (fd > 63)
        return 0;

    const void *mainloop = (const void *)(uintptr_t)context;
    if ((load_word(mainloop, (fd >> 5) * 4u) &
         (UINT32_C(1) << (fd & 31u))) == 0)
        return 0;

    uint64_t event_value;
    (void)read((int)fd, &event_value, sizeof event_value);

    esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    void *completed = load_pointer(_ZL25s_completed_searches_head, 0);
    store_word(_ZL25s_completed_searches_head, 0, 0);
    store_word(_ZL25s_completed_searches_tail, 0, 0);
    esp_openthread_task_switching_lock_release();

    while (completed != NULL) {
        void *search = load_pointer(completed, 0);
        void *next_completed = load_pointer(completed, 4);
        void *results = NULL;
        free(completed);

        esp_openthread_task_switching_lock_release();
        (void)mdns_query_async_get_results(search, UINT32_MAX, &results, NULL);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);

        void *search_results = results;
        uint32_t handle = (uint32_t)(uintptr_t)search;
        uint8_t *previous = _ZL17s_pending_queries;
        uint8_t *query = load_pointer(previous, PENDING_NEXT);

        while (query != NULL) {
            uint32_t first = load_word(query, HANDLE_0);
            uint32_t second = load_word(query, HANDLE_1);

            if (handle == first)
                store_word(query, HANDLE_0, 0);
            if (handle == second)
                store_word(query, HANDLE_1, 0);

            if (handle == first || handle == second) {
                switch (load_word(query, QUERY_KIND)) {
                case 0:
                    process_browse(query, search_results);
                    break;
                case 1:
                    process_service(query, search_results);
                    break;
                case 2:
                    process_host(query, search_results);
                    break;
                }
            }

            first = load_word(query, HANDLE_0);
            uint8_t *next = load_pointer(query, PENDING_NEXT);
            if (first == 0 && load_word(query, HANDLE_1) == 0) {
                store_pointer(previous, PENDING_NEXT, next);
                free(query);
                next = load_pointer(previous, PENDING_NEXT);
            } else {
                previous = load_pointer(previous, PENDING_NEXT);
            }
            query = next;
        }

        _ZL30mdns_query_results_free_lockedP13mdns_result_s(results);
        esp_openthread_task_switching_lock_release();
        mdns_query_async_delete(search);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);
        completed = next_completed;
    }

    return 0;
}
