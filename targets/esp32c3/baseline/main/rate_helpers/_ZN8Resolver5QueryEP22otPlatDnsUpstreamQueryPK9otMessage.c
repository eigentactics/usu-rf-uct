/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t _ZL3TAG[];
extern _Thread_local int resolver_errno __asm__("errno");
extern void _ZTH5errno(void) __attribute__((weak));

extern void *query_memset(void *, int, size_t) __asm__("memset");
extern void *query_memcpy(void *, const void *, size_t) __asm__("memcpy");

/* The original exit paths leave the last call's a0 value intact. */
extern uint32_t query_log(int, const char *, const char *, ...) __asm__("esp_log");
extern uint32_t esp_log_timestamp(void);

extern void *esp_openthread_get_backbone_netif(void);
extern const uint8_t *esp_openthread_get_lwip_backbone_netif(void);
extern void esp_openthread_task_switching_lock_release(void);
extern int esp_openthread_task_switching_lock_acquire(uint32_t);
extern int esp_netif_get_dns_info(void *, int, void *);

extern uint16_t otMessageGetLength(const void *);
extern uint16_t otMessageRead(const void *, uint16_t, void *, uint16_t);
extern const char *ipaddr_ntoa(const void *);
extern int32_t lwip_sendto(int, const void *, size_t, int, const void *, uint32_t);

typedef struct __attribute__((may_alias)) {
    uint32_t reserved;
    int socket_fd;
} ResolverTransaction;

extern ResolverTransaction *
_ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh(
    uint32_t, uint32_t, uint8_t);

typedef struct {
    uint32_t address[4];
    uint32_t zone_and_padding;
    uint8_t type;
    uint8_t padding[3];
} ResolverDnsInfo;

typedef struct {
    uint8_t length;
    uint8_t family;
    uint16_t port;
    uint32_t address;
    uint32_t zero[2];
} ResolverSockaddr4;

typedef struct {
    uint8_t length;
    uint8_t family;
    uint16_t port;
    uint32_t flowinfo;
    uint32_t address[4];
    uint32_t scope_id;
} ResolverSockaddr6;

uint32_t _ZN8Resolver5QueryEP22otPlatDnsUpstreamQueryPK9otMessage(
    uint32_t resolver, uint32_t query, uint32_t message)
{
    const char *tag = (const char *)_ZL3TAG;
    const void *msg = (const void *)(uintptr_t)message;
    ResolverSockaddr4 addr4 = {0};
    ResolverSockaddr6 addr6;
    ResolverDnsInfo dns;
    ResolverDnsInfo dns_from_netif;
    uint8_t payload[512];

    query_memset(&addr6, 0, sizeof(addr6));
    query_memset(&dns, 0, sizeof(dns));
    query_memset(&dns_from_netif, 0, sizeof(dns_from_netif));

    void *backbone = esp_openthread_get_backbone_netif();
    uint16_t length = otMessageGetLength(msg);
    if (length > 511) {
        uint32_t timestamp = esp_log_timestamp();
        /* Retail: esp_log(level, TAG, fmt, timestamp, TAG[, .LC8 "Query", line[, errno]]). */
        return query_log(1, tag, "E (%lu) %s: %s(%d): No DNS query buffer\n", timestamp, tag, "Query", 102);
    }
    if (otMessageRead(msg, 0, payload, sizeof(payload)) != length) {
        uint32_t timestamp = esp_log_timestamp();
        return query_log(1, tag, "E (%lu) %s: %s(%d): Failed to read query message\n", timestamp, tag, "Query", 103);
    }

    ResolverTransaction *transaction4 = NULL;
    ResolverTransaction *transaction6 = NULL;
    uint32_t result = 0;

    for (int slot = 0; slot < 3; ++slot) {
        esp_openthread_task_switching_lock_release();
        esp_netif_get_dns_info(backbone, slot, &dns_from_netif);
        esp_openthread_task_switching_lock_acquire(UINT32_MAX);

        result = (uint32_t)(uintptr_t)
            query_memcpy(&dns, &dns_from_netif, sizeof(dns));

        int ipv6 = dns.type == 6;
        if (ipv6) {
            if ((dns.address[0] | dns.address[1] |
                 dns.address[2] | dns.address[3]) == 0)
                continue;
        } else if (dns.type != 0 || dns.address[0] == 0) {
            continue;
        }

        uint32_t timestamp = esp_log_timestamp();
        const char *address_text = ipaddr_ntoa(&dns);
        query_log(3, tag, ipv6 ? "I (%lu) %s: Forward DNS query to v6: %s\n" : "I (%lu) %s: Forward DNS query to v4: %s\n",
                  timestamp, tag, address_text);

        ResolverTransaction **transaction = ipv6 ? &transaction6 : &transaction4;
        uint8_t family = ipv6 ? 10 : 2;
        if (*transaction == NULL) {
            *transaction =
                _ZN8Resolver25FindOrAllocateTransactionEP22otPlatDnsUpstreamQueryh(
                    resolver, query, family);
            if (*transaction == NULL) {
                timestamp = esp_log_timestamp();
                result = query_log(1, tag, ipv6 ? "E (%lu) %s: Failed to allocate ipv6 transaction\n"
                                                : "E (%lu) %s: Failed to allocate ipv4 transaction\n",
                                   timestamp, tag);
                continue;
            }
        }

        const void *destination;
        uint32_t destination_size;
        if (ipv6) {
            query_memset(&addr6, 0, sizeof(addr6));
            addr6.family = 10;
            addr6.port = 0x3500;
            query_memcpy(addr6.address, dns.address, sizeof(addr6.address));

            if ((dns.address[0] & UINT32_C(0xc0ff)) == UINT32_C(0x80fe)) {
                const uint8_t *netif = esp_openthread_get_lwip_backbone_netif();
                if (netif != NULL)
                    addr6.scope_id = (uint8_t)(netif[530] + 1);
                if (addr6.scope_id == 0) {
                    timestamp = esp_log_timestamp();
                    return query_log(1, tag, "E (%lu) %s: %s(%d): Failed to resolve scope id for link-local DNS server\n",
                                     timestamp, tag, "Query", 150);
                }
            }
            destination = &addr6;
            destination_size = sizeof(addr6);
        } else {
            addr4.length = 0;
            addr4.family = 2;
            addr4.port = 0x3500;
            addr4.address = dns.address[0];
            addr4.zero[0] = 0;
            addr4.zero[1] = 0;
            destination = &addr4;
            destination_size = sizeof(addr4);
        }

        esp_openthread_task_switching_lock_release();
        int32_t sent = lwip_sendto((*transaction)->socket_fd, payload, length,
                                   8, destination, destination_size);
        result = (uint32_t)esp_openthread_task_switching_lock_acquire(UINT32_MAX);
        if (sent < 0) {
            timestamp = esp_log_timestamp();
            if (_ZTH5errno != NULL)
                _ZTH5errno();
            return query_log(1, tag, ipv6 ? "E (%lu) %s: %s(%d): Failed to forward DNS query to v6 server: errno=%d\n"
                                  : "E (%lu) %s: %s(%d): Failed to forward DNS query to v4 server: errno=%d\n",
                             timestamp, tag, "Query", ipv6 ? 157 : 130, resolver_errno);
        }
    }

    return result;
}
