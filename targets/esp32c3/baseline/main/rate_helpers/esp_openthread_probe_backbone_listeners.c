/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct pbuf;
struct raw_pcb;
struct netif;

struct probe_ip_addr {
    uint32_t words[4];
    uint8_t zone;
    uint8_t zone_padding[3];
    uint8_t type;
    uint8_t type_padding[3];
};

extern uint8_t s_icmp_send_pcb[];

extern struct pbuf *pbuf_alloc(int layer, uint16_t length, int type);
extern uint8_t pbuf_free(struct pbuf *p);
extern struct netif *esp_openthread_get_lwip_backbone_netif(void);
extern void raw_bind_netif(struct raw_pcb *pcb, const struct netif *netif);
extern int8_t raw_sendto(struct raw_pcb *pcb, struct pbuf *p,
                         const struct probe_ip_addr *destination);

/* Keep the out-of-line memset call even when built with optimization. */
extern void *probe_memset(void *, int, size_t) __asm__("memset");

typedef void *payload_slot_t __attribute__((__may_alias__));
typedef struct raw_pcb *pcb_slot_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

uint32_t esp_openthread_probe_backbone_listeners(void)
{
    struct pbuf *p = pbuf_alloc(54, 40, 640);
    if (p == NULL)
        return UINT32_C(257);

    uint8_t *payload = *(payload_slot_t *)((uint8_t *)p + 4);
    probe_memset(payload + 1, 0, 39);
    payload[0] = UINT8_C(0x82);
    *(halfword_t *)(payload + 4) = UINT16_C(0xe803);

    struct raw_pcb *pcb = *(pcb_slot_t *)s_icmp_send_pcb;
    const struct probe_ip_addr destination = {
        .words = { UINT32_C(0x000002ff), 0, 0, UINT32_C(0x01000000) },
        .type = 6
    };

    uint8_t *pcb_bytes = (uint8_t *)pcb;
    *(halfword_t *)(pcb_bytes + 68) = 2;
    pcb_bytes[70] = 1;

    struct netif *netif = esp_openthread_get_lwip_backbone_netif();
    raw_bind_netif(pcb, netif);

    pcb = *(pcb_slot_t *)s_icmp_send_pcb;
    int8_t result = raw_sendto(pcb, p, &destination);
    pbuf_free(p);

    return result == 0 ? UINT32_C(0) : UINT32_MAX;
}
