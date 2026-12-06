/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct ip4_addr {
    uint32_t addr;
};

extern void *_ZN3idf10TcpSession11FindSessionERK8ip4_addrtt(
    const struct ip4_addr *, uint16_t, uint16_t);
extern void _ZN3idf10TcpSession9ForwardV4EPht(
    void *, unsigned char *, uint16_t);
extern uint8_t pbuf_free(void *);

static uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint16_t load_be16(const unsigned char *p)
{
    return (uint16_t)(((uint32_t)p[0] << 8) | (uint32_t)p[1]);
}

uint32_t _ZL20tcp_raw_recv_handlerPvP7raw_pcbP4pbufPK7ip_addr(
    uint32_t arg, uint32_t pcb, uint32_t pbuf)
{
    (void)arg;
    (void)pcb;

    unsigned char *p = (unsigned char *)(uintptr_t)pbuf;
    uint16_t total_len = load_le16(p + 8);
    uint16_t len = load_le16(p + 10);
    if (len != total_len || total_len < 40)
        return 0;

    unsigned char *payload = (unsigned char *)(uintptr_t)load_le32(p + 4);
    struct ip4_addr src = { load_le32(payload + 12) };
    uint16_t src_port = load_be16(payload + 20);
    uint16_t dst_port = load_be16(payload + 22);

    void *session = _ZN3idf10TcpSession11FindSessionERK8ip4_addrtt(
        &src, src_port, dst_port);
    if (!session)
        return 0;

    total_len = load_le16(p + 8);
    payload = (unsigned char *)(uintptr_t)load_le32(p + 4);
    _ZN3idf10TcpSession9ForwardV4EPht(session, payload, total_len);
    pbuf_free(p);
    return 1;
}
