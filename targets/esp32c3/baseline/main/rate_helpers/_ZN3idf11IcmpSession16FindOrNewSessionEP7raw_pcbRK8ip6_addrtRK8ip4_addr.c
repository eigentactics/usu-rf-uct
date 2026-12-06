/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t _ZN3idf11IcmpSession19s_icmp_session_listE[];

extern uint16_t _ZN3idf11IcmpSession16get_next_icmp_IDEv(void);
extern uint32_t _ZN3idf11IcmpSession11FindSessionERK8ip6_addrtRK8ip4_addr(
    uint32_t, uint16_t, uint32_t);
extern void _ZN3idf11IcmpSessionC1EP7raw_pcbRK8ip6_addrtRK8ip4_addrt(
    void *, uint32_t, uint32_t, uint16_t, uint32_t, uint16_t);
extern void _ZN3idf11IcmpSession16OnSessionTimeoutEPv(void *);

extern uint32_t esp_openthread_get_alloc_caps(void);
extern void *heap_caps_calloc(size_t, size_t, uint32_t);
extern uint32_t esp_log_timestamp(void);
extern void esp_log(int, const char *, const char *, ...);
extern void sys_untimeout(void (*)(void *), void *);
extern void sys_timeout(uint32_t, void (*)(void *), void *);

static inline uint32_t load_word(const void *address)
{
    uint32_t value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

static inline void store_word(void *address, uint32_t value)
{
    __builtin_memcpy(address, &value, sizeof value);
}

uint32_t _ZN3idf11IcmpSession16FindOrNewSessionEP7raw_pcbRK8ip6_addrtRK8ip4_addr(
    uint32_t pcb, uint32_t ip6, uint32_t icmp_id, uint32_t ip4)
{
    uint16_t next_id = _ZN3idf11IcmpSession16get_next_icmp_IDEv();
    uint32_t found = _ZN3idf11IcmpSession11FindSessionERK8ip6_addrtRK8ip4_addr(
        ip6, (uint16_t)icmp_id, ip4);

    if (found != 0) {
        uint8_t *session = (uint8_t *)(uintptr_t)found;

        sys_untimeout(_ZN3idf11IcmpSession16OnSessionTimeoutEPv, session);
        store_word(session, pcb);
        __builtin_memcpy(session + 32, &next_id, sizeof next_id);
        sys_timeout(60000, _ZN3idf11IcmpSession16OnSessionTimeoutEPv, session);
        return found;
    }

    uint32_t caps = esp_openthread_get_alloc_caps();
    uint8_t *session = heap_caps_calloc(1, 44, caps);
    if (session == NULL) {
        uint32_t timestamp = esp_log_timestamp();
        esp_log(1, "NAT64", "E (%lu) %s: No memory for creating a new icmp session\n", timestamp, "NAT64");
        return 0;
    }

    _ZN3idf11IcmpSessionC1EP7raw_pcbRK8ip6_addrtRK8ip4_addrt(
        session, pcb, ip6, (uint16_t)icmp_id, ip4, next_id);

    uint8_t *head_slot = _ZN3idf11IcmpSession19s_icmp_session_listE;
    uint32_t old_head = load_word(head_slot);
    uint32_t new_head = (uint32_t)(uintptr_t)session;

    if (old_head != 0) {
        store_word((uint8_t *)(uintptr_t)old_head + 40, new_head);
    }
    store_word(session + 36, old_head);
    store_word(head_slot, new_head);

    sys_timeout(60000, _ZN3idf11IcmpSession16OnSessionTimeoutEPv, session);
    return load_word(head_slot);
}
