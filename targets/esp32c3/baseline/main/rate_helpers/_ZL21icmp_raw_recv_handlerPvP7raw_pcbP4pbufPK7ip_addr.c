/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

struct pbuf;

extern uint16_t pbuf_copy_partial(const struct pbuf *, void *,
                                  uint16_t, uint16_t);
extern uint8_t pbuf_free(struct pbuf *);

extern void *_ZN3idf11IcmpSession11FindSessionERK8ip4_addrt(
    const void *, uint16_t);
extern int _ZN3idf11IcmpSession10Forward2V6EPht(
    void *, uint8_t *, uint16_t);

extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t _ZL21icmp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr(
    uint32_t arg, uint32_t raw_pcb, uint32_t pbuf_addr, uint32_t src_addr,
    uint32_t arg4, uint32_t arg5, uint32_t arg6)
{
    (void)arg;
    (void)raw_pcb;
    (void)arg4;
    (void)arg5;
    (void)arg6;

    struct pbuf *p = (struct pbuf *)(uintptr_t)pbuf_addr;
    const unsigned char *fields = (const unsigned char *)p;
    uint16_t len = load_le16(fields + 10);
    uint16_t total = load_le16(fields + 8);

    if (len != total || total < 28)
        return 0;

    uint8_t *packet;
    if (load_le32(fields) != 0) {
        packet = malloc(total);
        (void)pbuf_copy_partial(p, packet, total, 0);
    } else {
        packet = (uint8_t *)(uintptr_t)load_le32(fields + 4);
    }

    uint16_t id = (uint16_t)(((uint16_t)packet[24] << 8) | packet[25]);
    void *session = _ZN3idf11IcmpSession11FindSessionERK8ip4_addrt(
        (const void *)(uintptr_t)src_addr, id);
    if (session == NULL)
        return 0;

    uint16_t forward_len = (uint16_t)(load_le16(fields + 8) - 20);
    if (_ZN3idf11IcmpSession10Forward2V6EPht(session, packet, forward_len)
        != 0) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "NAT64", "E (%lu) %s: %s(%d): failed to forward\n", timestamp, "NAT64", "icmp_raw_recv_handler", 196);
        return 0;
    }

    (void)pbuf_free(p);
    return 1;
}
