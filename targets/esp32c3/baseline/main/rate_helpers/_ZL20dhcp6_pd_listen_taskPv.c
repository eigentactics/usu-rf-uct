/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

struct netif;
struct udp_pcb;
struct pbuf;
struct ip_addr;

typedef void (*udp_recv_fn)(void *, struct udp_pcb *, struct pbuf *,
                            const struct ip_addr *, uint16_t);

extern uint8_t _ZL14s_dhcp6_pd_pcb[];
extern uint8_t ip_addr_any_type[];

extern struct netif *netif_get_by_index(uint8_t);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);
extern struct udp_pcb *udp_new_ip_type(uint8_t);
extern int8_t udp_bind(struct udp_pcb *, const struct ip_addr *, uint16_t);
extern void udp_recv(struct udp_pcb *, udp_recv_fn, void *);
extern void udp_remove(struct udp_pcb *);
extern void _ZL16dhcp6_pd_recv_cbPvP7udp_pcbP4pbufPK7ip_addrt(
    void *, struct udp_pcb *, struct pbuf *, const struct ip_addr *, uint16_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef struct udp_pcb *alias_pcb_ptr __attribute__((__may_alias__));

uint32_t _ZL20dhcp6_pd_listen_taskPv(uint32_t arg)
{
    const uint8_t *request = (const uint8_t *)(uintptr_t)arg;

    if (netif_get_by_index(request[4]) == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        uint32_t index_word = *(const alias_u32 *)(const void *)(request + 4);
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Netif index %lu not found\n", timestamp, "OPENTHREAD", "dhcp6_pd_listen_task", 333, index_word);
        return 258;
    }

    uint8_t enable = request[0];
    alias_pcb_ptr *slot = (alias_pcb_ptr *)(void *)_ZL14s_dhcp6_pd_pcb;
    struct udp_pcb *pcb = *slot;

    if (!enable) {
        if (pcb != NULL) {
            udp_remove(pcb);
            *slot = NULL;
        }
        return 0;
    }

    if (pcb != NULL)
        return 0;

    pcb = udp_new_ip_type(6);
    *slot = pcb;

    if (pcb == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: %s(%d): Failed to allocate PCB\n", timestamp, "OPENTHREAD", "dhcp6_pd_listen_task", 342);
        timestamp = esp_log_timestamp();
        esp_log(1, "OPENTHREAD", "E (%lu) %s: Finished dhcp6_pd_listen_task with some errors\n", timestamp, "OPENTHREAD");
        return 257;
    }

    uint32_t index_word = *(const alias_u32 *)(const void *)(request + 4);
    uint8_t *pcb_bytes = (uint8_t *)(void *)pcb;
    *(alias_u16 *)(void *)(pcb_bytes + 58) = 546;
    pcb_bytes[48] = (uint8_t)index_word;

    (void)udp_bind(pcb, (const struct ip_addr *)(const void *)ip_addr_any_type,
                   546);
    udp_recv(*slot, _ZL16dhcp6_pd_recv_cbPvP7udp_pcbP4pbufPK7ip_addrt, NULL);
    return 0;
}
