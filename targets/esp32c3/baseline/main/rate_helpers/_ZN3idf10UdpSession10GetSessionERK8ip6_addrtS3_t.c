/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint8_t _ZN3idf10UdpSession14s_session_listE[];

extern uint32_t esp_openthread_get_alloc_caps(void);
extern void *heap_caps_calloc(size_t count, size_t size, uint32_t caps);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int level, const char *tag, const char *format, ...);

extern void _ZN3idf10UdpSessionC1ERK8ip6_addrtS3_t(
    void *session, const void *src, uint16_t src_port,
    const void *dst, uint16_t dst_port);
extern int _ZN3idf10UdpSession4InitEt(void *session, uint16_t src_port);
extern bool _ZN3idf10UdpSession7MatchesERK8ip6_addrtS3_t(
    void *session, const void *src, uint16_t src_port,
    const void *dst, uint16_t dst_port);

typedef uint32_t session_word __attribute__((__may_alias__));

uint32_t _ZN3idf10UdpSession10GetSessionERK8ip6_addrtS3_t(
    uint32_t src_addr, uint32_t src_port, uint32_t dst_addr, uint32_t dst_port)
{
    volatile session_word *const head_slot =
        (volatile session_word *)(void *)_ZN3idf10UdpSession14s_session_listE;
    const void *const src = (const void *)(uintptr_t)src_addr;
    const void *const dst = (const void *)(uintptr_t)dst_addr;
    uint32_t current = *head_slot;

    while (current != 0) {
        void *session = (void *)(uintptr_t)current;
        if (_ZN3idf10UdpSession7MatchesERK8ip6_addrtS3_t(
                session, src, (uint16_t)src_port, dst, (uint16_t)dst_port)) {
            return current;
        }
        current = *(const volatile session_word *)
            ((const uint8_t *)session + 40);
    }

    uint32_t caps = esp_openthread_get_alloc_caps();
    void *session = heap_caps_calloc(1, 48, caps);
    if (session != NULL) {
        _ZN3idf10UdpSessionC1ERK8ip6_addrtS3_t(
            session, src, (uint16_t)src_port, dst, (uint16_t)dst_port);

        if (_ZN3idf10UdpSession4InitEt(session, (uint16_t)src_port) == 0) {
            uint32_t old_head = *head_slot;
            uint32_t new_head = (uint32_t)(uintptr_t)session;

            if (old_head != 0) {
                *(volatile session_word *)((uintptr_t)old_head + 44u) =
                    new_head;
            }
            *(volatile session_word *)((uint8_t *)session + 40) = old_head;
            *head_slot = new_head;
            return new_head;
        }
    }

    uint32_t timestamp = esp_log_timestamp();
    esp_log(1, "NAT64", "E (%lu) %s: No memory for creating a new udp session\n", timestamp, "NAT64");
    return 0;
}
