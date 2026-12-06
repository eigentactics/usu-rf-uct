/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct esp_netif_obj;
struct netif;
struct ip4_addr;
struct ip_addr;
struct pbuf;
struct raw_pcb;

typedef int8_t (*netif_init_fn)(struct netif *);
typedef int8_t (*netif_input_fn)(struct pbuf *, struct netif *);
typedef uint8_t (*raw_recv_fn)(void *, struct raw_pcb *, struct pbuf *,
                               const struct ip_addr *);

extern uint8_t _ZL13s_nat64_netif[];
extern uint8_t _ZL18s_backbone_raw_pcb[];
extern uint8_t _ZL23s_backbone_icmp_raw_pcb[];
extern uint8_t _ZL25s_nat64_netif_initialized[];

extern struct esp_netif_obj *esp_openthread_get_backbone_netif(void);
extern struct netif *to_underlying_lwip_netif(struct esp_netif_obj *);
extern struct netif *netif_add(struct netif *, const struct ip4_addr *,
                               const struct ip4_addr *, const struct ip4_addr *,
                               void *, netif_init_fn, netif_input_fn);
extern int8_t tcpip_input(struct pbuf *, struct netif *);
extern int8_t _ZL19netif_init_internalP5netif(struct netif *);
extern void netif_set_link_up(struct netif *);
extern void netif_set_up(struct netif *);

extern struct raw_pcb *raw_new_ip_type(uint8_t, uint8_t);
extern void raw_bind_netif(struct raw_pcb *, const struct netif *);
extern void raw_recv(struct raw_pcb *, raw_recv_fn, void *);
extern uint8_t _ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr(
    void *, struct raw_pcb *, struct pbuf *, const struct ip_addr *);
extern uint8_t _ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr(
    void *, struct raw_pcb *, struct pbuf *, const struct ip_addr *);

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

typedef uint32_t word_slot __attribute__((__may_alias__));
typedef struct raw_pcb *pcb_slot __attribute__((__may_alias__));

uint32_t _ZL19nat64_netif_do_initPv(void)
{
    struct netif *backbone =
        to_underlying_lwip_netif(esp_openthread_get_backbone_netif());
    struct netif *nat64 = (struct netif *)(void *)_ZL13s_nat64_netif;
    pcb_slot *tcp = (pcb_slot *)(void *)_ZL18s_backbone_raw_pcb;
    pcb_slot *icmp = (pcb_slot *)(void *)_ZL23s_backbone_icmp_raw_pcb;
    int line;

    if (netif_add(nat64, NULL, NULL, NULL, NULL,
                  _ZL19netif_init_internalP5netif, tcpip_input) == NULL) {
        line = 232;
        goto fail;
    }

    netif_set_link_up(nat64);
    netif_set_up(nat64);
    *(word_slot *)(void *)(_ZL13s_nat64_netif + 492) = 0;

    struct raw_pcb *pcb = raw_new_ip_type(0, 6);
    *tcp = pcb;
    if (pcb == NULL) {
        line = 240;
        goto fail;
    }

    pcb = raw_new_ip_type(0, 1);
    *icmp = pcb;
    if (pcb == NULL) {
        line = 242;
        goto fail;
    }

    raw_bind_netif(*tcp, backbone);
    raw_bind_netif(*icmp, backbone);
    raw_recv(*tcp, _ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr, NULL);
    raw_recv(*icmp, _ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr, NULL);
    _ZL25s_nat64_netif_initialized[0] = 1;
    return 0;

fail:
    {
        uint32_t timestamp = esp_log_timestamp();
        const char *tag = "NAT64";
        const char *message = line == 232 ? "E (%lu) %s: %s(%d): Failed to add nat64 interface\n"
                              : line == 240 ? "E (%lu) %s: %s(%d): Failed to create backbone raw socket\n"
                                            : "E (%lu) %s: %s(%d): Failed to create backbone raw icmp pcb\n";
        esp_log(1, tag, message, timestamp, tag, "nat64_netif_do_init", line);
        return UINT32_MAX;
    }
}
