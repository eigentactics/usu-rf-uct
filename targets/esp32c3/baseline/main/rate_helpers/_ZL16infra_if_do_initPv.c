/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

struct netif;
struct raw_pcb;
struct pbuf;
struct ip_addr;

struct ip6_addr {
    uint32_t addr[4];
    uint8_t zone;
};

struct infra_group_addr {
    struct ip6_addr ip6;
    uint8_t type;
    uint8_t padding[3];
};

_Static_assert(offsetof(struct infra_group_addr, type) == 20,
               "Expected the ESP32-C3 lwIP address layout");
_Static_assert(sizeof(struct infra_group_addr) == 24,
               "Expected a 24-byte address object");

extern uint8_t _ZL7s_netif[];
extern uint8_t _ZL9s_raw_pcb[];

typedef struct netif *netif_slot_t __attribute__((__may_alias__));
typedef struct raw_pcb *raw_pcb_slot_t __attribute__((__may_alias__));
typedef uint16_t pcb_u16_t __attribute__((__may_alias__));

typedef uint8_t (*raw_recv_fn)(void *, struct raw_pcb *, struct pbuf *,
                               const struct ip_addr *);
typedef void (*netif_status_fn)(struct netif *);

extern int8_t mld6_joingroup_netif(struct netif *, const struct ip6_addr *);
extern struct raw_pcb *raw_new_ip_type(uint8_t, uint8_t);
extern void raw_bind_netif(struct raw_pcb *, const struct netif *);
extern void raw_recv(struct raw_pcb *, raw_recv_fn, void *);
extern void netif_set_status_callback(struct netif *, netif_status_fn);

extern uint8_t _ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr(
    void *, struct raw_pcb *, struct pbuf *, const struct ip_addr *);
extern void _ZL20netif_status_handlerP5netif(struct netif *);

uint32_t _ZL16infra_if_do_initPv(void)
{
    /*
     * The listing omits the bytes of the 24-byte initializer. This assumes
     * it is the unzoned IPv6 all-routers multicast address (ff02::2).
     */
    static const struct infra_group_addr all_routers = {
        .ip6 = {
            .addr = { UINT32_C(0x000002ff), 0, 0, UINT32_C(0x02000000) },
            .zone = 0
        },
        .type = 6
    };
    struct infra_group_addr group;
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    volatile netif_slot_t *const netif_slot =
        (volatile netif_slot_t *)(void *)_ZL7s_netif;
    volatile raw_pcb_slot_t *const pcb_slot =
        (volatile raw_pcb_slot_t *)(void *)_ZL9s_raw_pcb;

    copy(&group, &all_routers, sizeof group);
    if (mld6_joingroup_netif(*netif_slot, &group.ip6) != 0)
        return UINT32_MAX;

    struct raw_pcb *pcb = raw_new_ip_type(6, 58);
    volatile unsigned char *bytes = (volatile unsigned char *)pcb;

    bytes[51] = UINT8_MAX;
    bytes[59] = UINT8_MAX;
    uint8_t flags = bytes[57];
    struct netif *netif = *netif_slot;
    bytes[57] = (uint8_t)(flags | 4u);
    bytes[70] = 1;
    *(volatile pcb_u16_t *)(bytes + 68) = 2;
    *pcb_slot = pcb;

    raw_bind_netif(pcb, netif);

    netif = *netif_slot;
    pcb = *pcb_slot;
    raw_recv(pcb, _ZL27icmp6_recv_backbone_handlerPvP7raw_pcbP4pbufPK7ip_addr,
             netif);
    netif_set_status_callback(*netif_slot, _ZL20netif_status_handlerP5netif);

    return 0;
}
