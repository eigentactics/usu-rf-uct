/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct pbuf;
struct raw_pcb;
struct netif;

struct ip_addr {
    uint32_t addr[4];
    uint32_t zone;
    uint8_t type;
    uint8_t padding[3];
};

extern uint8_t s_netif_listener_lists[];
extern uint8_t s_icmp_send_pcb[];

extern struct pbuf *pbuf_alloc(int layer, uint16_t length, int type);
extern uint8_t pbuf_free(struct pbuf *p);
extern struct netif *esp_openthread_get_lwip_backbone_netif(void);
extern void raw_bind_netif(struct raw_pcb *pcb, const struct netif *netif);
extern int8_t raw_sendto(struct raw_pcb *pcb, struct pbuf *p,
                        const struct ip_addr *dst);

/* Keep the record copy as an external call to memcpy. */
extern void *copy_record_address(void *, const void *, size_t) __asm__("memcpy");

typedef struct __attribute__((packed, may_alias)) {
    void *value;
} pointer_slot;

typedef struct __attribute__((packed, may_alias)) {
    uint16_t value;
} halfword_slot;

typedef struct __attribute__((packed, may_alias)) {
    uint32_t value;
} word_slot;

static inline void *load_pointer(const void *base, size_t offset)
{
    return ((const pointer_slot *)((const uint8_t *)base + offset))->value;
}

static inline void store_halfword(uint8_t *dst, uint16_t value)
{
    ((halfword_slot *)dst)->value = value;
}

static inline void store_word(uint8_t *dst, uint32_t value)
{
    ((word_slot *)dst)->value = value;
}

uint32_t send_mldv2_report_netif(void)
{
    const uint8_t *list = load_pointer(s_netif_listener_lists, 0);
    if (list == NULL) {
        return 261;
    }

    uint16_t count = 0;
    for (; list != NULL; list = load_pointer(list, 8)) {
        for (const uint8_t *entry = load_pointer(list, 4);
             entry != NULL; entry = load_pointer(entry, 24)) {
            count = (uint16_t)(count + 1u);
        }
    }

    struct pbuf *p = pbuf_alloc(54, (uint16_t)(8u + 20u * count), 640);
    if (p == NULL) {
        return 257;
    }

    uint8_t *out = load_pointer(p, 4);
    out[0] = 143;
    store_halfword(out + 5, 0);
    store_word(out + 1, 0);
    list = load_pointer(s_netif_listener_lists, 0);
    store_halfword(out + 6, (uint16_t)((count << 8) | (count >> 8)));
    out += 8;

    for (; list != NULL; list = load_pointer(list, 8)) {
        for (const uint8_t *entry = load_pointer(list, 4);
             entry != NULL; entry = load_pointer(entry, 24)) {
            out[1] = 0;
            store_halfword(out + 2, 0);
            out[0] = 2;
            copy_record_address(out + 4, entry, 16);
            out += 20;
        }
    }

    struct raw_pcb *pcb = load_pointer(s_icmp_send_pcb, 0);
    uint8_t *pcb_bytes = (uint8_t *)pcb;
    store_halfword(pcb_bytes + 68, 2);
    pcb_bytes[70] = 1;

    struct netif *netif = esp_openthread_get_lwip_backbone_netif();
    raw_bind_netif(pcb, netif);

    pcb = load_pointer(s_icmp_send_pcb, 0);
    const struct ip_addr dst = {
        .addr = {0x000002ffu, 0, 0, 0x16000000u},
        .zone = 0,
        .type = 6,
        .padding = {0, 0, 0},
    };
    int8_t status = raw_sendto(pcb, p, &dst);
    pbuf_free(p);
    return status == 0 ? 1u : UINT32_MAX;
}
