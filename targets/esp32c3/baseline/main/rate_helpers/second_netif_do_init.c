/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct netif;
struct raw_pcb;
struct pbuf;
struct ip_addr;

struct ip6_addr {
    uint32_t addr[4];
    uint8_t zone;
    uint8_t padding[3];
};

typedef uint8_t (*raw_recv_fn)(void *, struct raw_pcb *, struct pbuf *,
                               const struct ip_addr *);

extern uint8_t s_ra_txCount[];
_Alignas(4) extern uint8_t s_ra_moment_last[];
_Alignas(4) extern uint8_t s_netif[];
_Alignas(4) extern uint8_t s_raw_pcb[];

extern int64_t esp_timer_get_time(void);
extern int8_t mld6_joingroup_netif(struct netif *, const struct ip6_addr *);
extern struct raw_pcb *raw_new_ip_type(uint8_t, uint8_t);
extern void raw_bind_netif(struct raw_pcb *, const struct netif *);
extern void raw_recv(struct raw_pcb *, raw_recv_fn, void *);
extern void netif_set_status_callback(struct netif *, void (*)(struct netif *));
extern uint8_t icmp6_recv_second_handler(void *, struct raw_pcb *,
                                        struct pbuf *, const struct ip_addr *);
extern void second_netif_status_handler(struct netif *);

uint32_t second_netif_do_init(void)
{
    struct netif *netif;

    s_ra_txCount[0] = 0;
    uint64_t now = (uint64_t)esp_timer_get_time();
    uint32_t low = (uint32_t)now;
    uint32_t high = (uint32_t)(now >> 32);
    __builtin_memcpy(s_ra_moment_last, &low, sizeof low);
    __builtin_memcpy(&netif, s_netif, sizeof netif);
    __builtin_memcpy(s_ra_moment_last + 4, &high, sizeof high);

    /* lwIP's IPv6 ip_addr_t representation of ff02::2, with no zone. */
    struct {
        struct ip6_addr ip6;
        uint8_t type;
        uint8_t padding[3];
    } group = {
        .ip6 = { .addr = { 0x000002ffu, 0, 0, 0x02000000u } },
        .type = 6
    };

    if (mld6_joingroup_netif(netif, &group.ip6) != 0)
        return UINT32_MAX;

    struct raw_pcb *pcb = raw_new_ip_type(6, 58);
    uint8_t *bytes = (uint8_t *)__builtin_assume_aligned(pcb, 4);

    bytes[51] = UINT8_MAX;
    bytes[59] = UINT8_MAX;
    uint8_t flags = bytes[57];
    __builtin_memcpy(&netif, s_netif, sizeof netif);
    bytes[57] = (uint8_t)(flags | 4u);
    bytes[70] = 1;
    const uint16_t checksum_offset = 2;
    __builtin_memcpy(bytes + 68, &checksum_offset, sizeof checksum_offset);

    __builtin_memcpy(s_raw_pcb, &pcb, sizeof pcb);
    raw_bind_netif(pcb, netif);

    __builtin_memcpy(&netif, s_netif, sizeof netif);
    __builtin_memcpy(&pcb, s_raw_pcb, sizeof pcb);
    raw_recv(pcb, icmp6_recv_second_handler, netif);

    __builtin_memcpy(&netif, s_netif, sizeof netif);
    netif_set_status_callback(netif, second_netif_status_handler);
    return 0;
}
