/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t _ZN3idf10TcpSession14s_session_listE[];

extern uint32_t _ZN3idf10TcpSession11FindSessionERK8ip6_addrtS3_t(
    uint32_t, uint16_t, uint32_t, uint16_t);
extern uint16_t _ZN3idf10TcpSession17FindNextLocalPortEv(void);
extern void _ZN3idf10TcpSessionC1EP7raw_pcbRK8ip6_addrtS5_tt(
    uint32_t, uint32_t, uint32_t, uint16_t, uint32_t, uint16_t, uint16_t);

extern uint32_t esp_openthread_get_alloc_caps(void);
extern void *heap_caps_calloc(size_t, size_t, uint32_t);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);

typedef uint32_t session_word __attribute__((__may_alias__));

uint32_t _ZN3idf10TcpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtS5_t(
    uint32_t pcb, uint32_t addr1, uint32_t port1,
    uint32_t addr2, uint32_t port2)
{
    uint32_t existing = _ZN3idf10TcpSession11FindSessionERK8ip6_addrtS3_t(
        addr1, (uint16_t)port1, addr2, (uint16_t)port2);
    if (existing != 0)
        return existing;

    uint16_t local_port = _ZN3idf10TcpSession17FindNextLocalPortEv();
    if (local_port == 0) {
        const char *tag = "NAT64";
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, tag, "E (%lu) %s: No ports for creating a new tcp session\n", timestamp, tag);
        return 0;
    }

    uint32_t caps = esp_openthread_get_alloc_caps();
    uint8_t *storage = heap_caps_calloc(1, 48, caps);
    if (storage == NULL) {
        const char *tag = "NAT64";
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, tag, "E (%lu) %s: No memory for creating a new tcp session\n", timestamp, tag);
        return 0;
    }

    uint32_t session = (uint32_t)(uintptr_t)storage;
    _ZN3idf10TcpSessionC1EP7raw_pcbRK8ip6_addrtS5_tt(
        session, pcb, addr1, (uint16_t)port1, addr2, (uint16_t)port2,
        local_port);

    session_word *head =
        (session_word *)(void *)_ZN3idf10TcpSession14s_session_listE;
    uint32_t old_head = *head;
    if (old_head != 0)
        *(session_word *)((uintptr_t)old_head + 44u) = session;
    *(session_word *)(void *)(storage + 40u) = old_head;
    *head = session;

    return session;
}
