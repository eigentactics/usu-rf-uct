/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t g_ble_con_interval_min[];

/* Keep these copies as calls to the external memcpy symbol. */
extern void *copy_from_exchange(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t read_halfword(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static inline uintptr_t exchange_address(uint32_t offset)
{
    typedef uintptr_t (*map_fn)(uint32_t);
    return ((map_fn)r_plf_funcs_p[47])(offset);
}

static inline void report_assertion(uint32_t line)
{
    typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
    ((assert_fn)r_plf_funcs_p[2])(0, "lld_adv.c", line);
}

static inline uint8_t resolving_list_index(uint16_t offset)
{
    return (uint8_t)(((uint32_t)offset - UINT32_C(0x0c60)) / 52u);
}

static inline void copy_address(uint8_t *dst, const uint8_t *src)
{
    *(alias_u32 *)dst = *(const alias_u32 *)src;
    *(alias_u16 *)(dst + 4) = *(const alias_u16 *)(src + 4);
}

static inline void clear_address(uint8_t *dst)
{
    *(alias_u32 *)dst = 0;
    *(alias_u16 *)(dst + 4) = 0;
}

uint32_t r_lld_adv_pkt_rx_connect_ind_hack(void *arg)
{
    typedef const uint8_t *(*config_fn)(void *);
    typedef uint32_t (*access_address_check_fn)(uint32_t);
    typedef uint32_t (*channel_count_fn)(uint8_t *);
    typedef uint32_t (*address_compare_fn)(uint8_t *, uint8_t *);
    typedef void (*connect_post_fn)(void *, uint8_t *, uint8_t *,
                                    uint8_t *, uint8_t *, uint32_t);

    struct {
        _Alignas(uint32_t) uint8_t peer[6];
        _Alignas(uint32_t) uint8_t peer_rpa[6];
        _Alignas(uint32_t) uint8_t local_rpa[6];
        _Alignas(uint32_t) uint8_t packet[34];
    } scratch;

    uint32_t rx_offset =
        20u * ((const volatile uint8_t *)p_lld_env)[216];

    uintptr_t base = exchange_address(0x1000);
    if ((read_halfword(base + rx_offset + 4u) & 0x0fu) != 5u) {
        report_assertion(0x86a);
        return 0;
    }

    base = exchange_address(0x1000);
    uint16_t packet_offset = read_halfword(base + rx_offset + 18u);
    uintptr_t packet_address = exchange_address(packet_offset);
    void *copy_result = copy_from_exchange(
        scratch.packet, (const void *)packet_address, sizeof scratch.packet);

    uint32_t access_address = *(const alias_u32 *)(scratch.packet + 12);
    if ((uint16_t)access_address == (access_address >> 16))
        return 0;

    const uint8_t *config = ((config_fn)r_plf_funcs_p[60])(copy_result);
    if (((const volatile uint8_t *)config)[36] != 0) {
        access_address_check_fn check =
            (access_address_check_fn)r_ip_funcs_p[632];
        if (check != NULL && check(access_address) == 0)
            return 0;
    }

    uint16_t timeout = *(const alias_u16 *)(scratch.packet + 26);
    if ((uint16_t)(timeout - 10u) > 0x0c76u)
        return 0;

    uint16_t interval = *(const alias_u16 *)(scratch.packet + 22);
    if (interval < read_halfword((uintptr_t)g_ble_con_interval_min) ||
        interval > 3200u)
        return 0;

    uint16_t latency = *(const alias_u16 *)(scratch.packet + 24);
    if (latency > 499u ||
        ((uint32_t)latency + 1u) * interval >= 4u * timeout)
        return 0;

    if (((channel_count_fn)r_modules_funcs_p[3])(scratch.packet + 28) <= 1u)
        return 0;
    if ((scratch.packet[32] & 0xe0u) != 0 ||
        (uint8_t)((scratch.packet[33] & 0x1fu) - 5u) > 11u)
        return 0;

    interval = *(const alias_u16 *)(scratch.packet + 22);
    uint16_t window_offset = *(const alias_u16 *)(scratch.packet + 20);
    if (interval < window_offset)
        return 0;

    int window_size = scratch.packet[19];
    int max_window_size = interval > 9u ? 8 : (int)interval - 1;
    if (window_size == 0 || window_size > max_window_size)
        return 0;

    base = exchange_address(0x1000);
    uint16_t peer_entry = read_halfword(base + rx_offset + 14u);
    uint32_t peer_flags;

    if (peer_entry == 0) {
        base = exchange_address(0x1000);
        peer_flags = (read_halfword(base + rx_offset + 4u) >> 6) & 1u;
        copy_address(scratch.peer, scratch.packet);
        clear_address(scratch.peer_rpa);
    } else {
        uintptr_t peer_address =
            exchange_address((uint16_t)(peer_entry + 24u));
        copy_from_exchange(scratch.peer, (const void *)peer_address, 6);

        base = exchange_address(0x0c60);
        uint32_t entry_offset = 52u * resolving_list_index(peer_entry);
        peer_flags = read_halfword(base + entry_offset) & 1u;

        base = exchange_address(0x0c60);
        int use_peer_rpa = 0;
        if ((read_halfword(base + entry_offset) & 0x0002u) != 0) {
            base = exchange_address(0x0c60);
            if ((read_halfword(base + entry_offset) & 0x0008u) != 0) {
                use_peer_rpa = ((address_compare_fn)r_modules_funcs_p[0])(
                                   scratch.packet, scratch.peer) == 0;
            }
        }

        if (use_peer_rpa) {
            copy_address(scratch.peer_rpa, scratch.packet);
            peer_flags |= 2u;
        } else {
            base = exchange_address(0x0c60);
            if ((read_halfword(base + entry_offset) & 0x0002u) != 0) {
                base = exchange_address(0x0c60);
                if ((read_halfword(base + entry_offset) & 0x0800u) == 0)
                    report_assertion(0x8a2);
            }
            clear_address(scratch.peer_rpa);
        }
    }

    uint32_t adv_offset = (uint32_t)(uintptr_t)arg * 90u;
    base = exchange_address(0x0400);
    if ((read_halfword(base + adv_offset + 20u) & 0x0004u) != 0) {
        base = exchange_address(0x0400);
        uint16_t local_entry = read_halfword(base + adv_offset + 44u);
        uint8_t index = resolving_list_index(local_entry);
        if (index > 9u)
            report_assertion(0x8b6);

        uint32_t entry_offset = 52u * index;
        base = exchange_address(0x0c60);
        if ((read_halfword(base + entry_offset) & 0x0020u) == 0)
            report_assertion(0x8b7);

        base = exchange_address(0x0c60);
        if ((read_halfword(base + entry_offset) & 0x0080u) == 0)
            report_assertion(0x8b8);

        uintptr_t local_address =
            exchange_address((uint16_t)(0x0c8eu + entry_offset));
        copy_from_exchange(scratch.local_rpa, (const void *)local_address, 6);
    } else {
        clear_address(scratch.local_rpa);
    }

    ((connect_post_fn)r_ip_funcs_p[478])(
        arg, scratch.packet, scratch.peer, scratch.peer_rpa,
        scratch.local_rpa, peer_flags);
    return 1;
}
