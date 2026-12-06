/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t _ZL3TAG[];
extern void *esp_openthread_get_backbone_netif(void);
extern uint32_t esp_openthread_get_alloc_caps(void);
extern void *heap_caps_realloc(void *, size_t, uint32_t);
extern void esp_openthread_task_switching_lock_release(void);
extern _Bool esp_openthread_task_switching_lock_acquire(uint32_t);
extern int esp_netif_get_netif_impl_name(void *, char *);
extern int lwip_socket(int, int, int);
extern int lwip_getsockopt(int, int, int, void *, uint32_t *);
extern int lwip_setsockopt(int, int, int, const void *, uint32_t);
extern int close(int);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);
extern void _ZTH5errno(void) __attribute__((__weak__));
extern _Thread_local int resolver_tls_errno __asm__("errno");

typedef uint32_t resolver_word __attribute__((__may_alias__));

static inline volatile resolver_word *resolver_words(uint32_t address)
{
    return (volatile resolver_word *)(uintptr_t)address;
}

uint32_t _ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh(
    uint32_t self, uint32_t query, uint32_t family)
{
    volatile resolver_word *resolver = resolver_words(self);
    uint32_t slot = resolver[1];
    void *backbone = esp_openthread_get_backbone_netif();

    if (backbone == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail 0x2e: esp_log(1, TAG, .LC3, timestamp, TAG). */
        esp_log(1, (const char *)_ZL3TAG, "E (%lu) %s: Backbone netif not set\n", timestamp, (const char *)_ZL3TAG);
        return 0;
    }

    int ipv6_only = 0;
    uint32_t option_len = 4;
    int want_ipv6_only = (family == 10);
    uint32_t count;

    for (uint32_t i = 0; i < (count = resolver[1]); ++i) {
        uint32_t offset = i * 8u;
        volatile resolver_word *entry = resolver_words(resolver[0] + offset);
        uint32_t owner = entry[0];

        if (owner == 0 || (int32_t)entry[1] < 0) {
            if (i < slot)
                slot = i;
        } else if (owner == query) {
            esp_openthread_task_switching_lock_release();
            int fd = (int32_t)resolver_words(resolver[0] + offset)[1];
            (void)lwip_getsockopt(fd, 41, 27, &ipv6_only, &option_len);
            (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
            if (ipv6_only == want_ipv6_only)
                return resolver[0] + offset;
        }
    }

    if (count == slot) {
        if (slot > 15) {
            uint32_t timestamp = esp_log_timestamp();
            /* Retail 0x80: esp_log(1, TAG, .LC5, timestamp, TAG, .LC4, line). */
            esp_log(1, (const char *)_ZL3TAG, "E (%lu) %s: %s(%d): Failed to allocate new transaction\n",
                    timestamp, (const char *)_ZL3TAG, "FindOrAllocateTransaction", 198);
            return 0;
        }

        uint32_t old_base = resolver[0];
        uint32_t caps = esp_openthread_get_alloc_caps();
        void *new_base = heap_caps_realloc((void *)(uintptr_t)old_base,
                                          (slot + 1u) * 8u, caps);
        if (new_base == NULL) {
            uint32_t timestamp = esp_log_timestamp();
            esp_log(1, (const char *)_ZL3TAG, "E (%lu) %s: %s(%d): Failed to allocate new transaction\n",
                    timestamp, (const char *)_ZL3TAG, "FindOrAllocateTransaction", 202);
            return 0;
        }

        uint32_t old_count = resolver[1];
        uint32_t base = (uint32_t)(uintptr_t)new_base;
        resolver[0] = base;
        resolver[1] = old_count + 1u;
        volatile resolver_word *entry = resolver_words(base + slot * 8u);
        entry[1] = UINT32_MAX;
        entry[0] = 0;
    }

    esp_openthread_task_switching_lock_release();
    int fd = lwip_socket((int)family, 2, want_ipv6_only ? 41 : 0);
    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    if (fd < 0) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail 0x18e: esp_log(1, TAG, .LC6, timestamp, TAG, .LC4, 212, fd). */
        esp_log(1, (const char *)_ZL3TAG, "E (%lu) %s: %s(%d): Failed to create socket for upstream resolver: %d\n",
                timestamp, (const char *)_ZL3TAG, "FindOrAllocateTransaction", 212, fd);
        return 0;
    }

    char ifname[6];
    esp_openthread_task_switching_lock_release();
    (void)esp_netif_get_netif_impl_name(backbone, ifname);
    if (lwip_setsockopt(fd, 0x0fff, 0x100b, ifname, 6) < 0) {
        uint32_t timestamp = esp_log_timestamp();
        if (_ZTH5errno != NULL)
            _ZTH5errno();
        int error = resolver_tls_errno;
        /* Retail 0x216: esp_log(1, TAG, .LC7, timestamp, TAG, errno). */
        esp_log(1, (const char *)_ZL3TAG, "E (%lu) %s: Unable to bind socket: errno %d\n", timestamp, (const char *)_ZL3TAG, error);
        (void)close(fd);
        (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
        return 0;
    }

    (void)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
    uint32_t address = resolver[0] + slot * 8u;
    volatile resolver_word *entry = resolver_words(address);
    entry[1] = (uint32_t)fd;
    entry[0] = query;
    return address;
}
