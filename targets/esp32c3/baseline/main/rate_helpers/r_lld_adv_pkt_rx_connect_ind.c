/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

/* Keep the explicit ROM-side copies as calls to the external symbol. */
extern void *rom_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t __attribute__((__may_alias__)) em_halfword;
typedef uintptr_t (*em_map_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*channel_count_fn)(uint8_t *);
typedef uint32_t (*address_compare_fn)(uint8_t *, uint8_t *);
typedef void (*connect_post_fn)(void *, uint8_t *, uint8_t *,
                                uint8_t *, uint8_t *, uint32_t);

static inline uintptr_t em_map(uint32_t offset)
{
    return ((em_map_fn)(uintptr_t)r_plf_funcs_p[47])(offset);
}

static inline uint16_t em_read16(uintptr_t address)
{
    return *(const volatile em_halfword *)address;
}

static inline uint16_t packet_read16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static inline void adv_assert(uint32_t line)
{
    ((assert_fn)(uintptr_t)r_plf_funcs_p[2])(0, "lld_adv.c", line);
}

static inline uint32_t resolving_index(uint16_t offset)
{
    return (uint8_t)(((uint32_t)offset - 0x0c60u) / 52u);
}

static inline uint16_t resolving_flags(uint32_t entry_offset)
{
    return em_read16(em_map(0x0c60u) + entry_offset);
}

static inline void copy_address(uint8_t *dst, const uint8_t *src)
{
    dst[0] = src[0];
    dst[1] = src[1];
    dst[2] = src[2];
    dst[3] = src[3];
    dst[4] = src[4];
    dst[5] = src[5];
}

uint32_t r_lld_adv_pkt_rx_connect_ind(void *arg)
{
    struct {
        _Alignas(4) uint8_t peer[6];
        _Alignas(4) uint8_t peer_rpa[6];
        _Alignas(4) uint8_t local_rpa[6];
        _Alignas(4) uint8_t packet[34];
    } rx;

    uint32_t desc =
        20u * ((const volatile uint8_t *)p_lld_env)[216];
    uint32_t flags;

    if ((em_read16(em_map(0x1000u) + desc + 4u) & 0x0fu) != 5u) {
        adv_assert(2040u);
        return 0;
    }

    uint16_t packet_offset = em_read16(em_map(0x1000u) + desc + 18u);
    rom_copy(rx.packet, (const void *)em_map(packet_offset), sizeof rx.packet);

    uint32_t timeout = packet_read16(rx.packet + 26);
    if ((uint16_t)(timeout - 10u) > 0x0c76u)
        return 0;

    uint32_t interval = packet_read16(rx.packet + 22);
    if ((uint16_t)(interval - 6u) > 0x0c7au)
        return 0;

    uint32_t latency = packet_read16(rx.packet + 24);
    if (latency > 499u || (latency + 1u) * interval >= 4u * timeout)
        return 0;

    if (((channel_count_fn)(uintptr_t)r_modules_funcs_p[3])
            (rx.packet + 28) <= 1u)
        return 0;

    if ((rx.packet[32] & 0xe0u) != 0 ||
        (uint8_t)((rx.packet[33] & 0x1fu) - 5u) > 11u)
        return 0;

    interval = packet_read16(rx.packet + 22);
    if (interval < packet_read16(rx.packet + 20))
        return 0;

    uint32_t window = rx.packet[19];
    if (window == 0 || (int32_t)window > (interval > 9u ? 8 : (int32_t)interval - 1))
        return 0;

    uint16_t peer_entry = em_read16(em_map(0x1000u) + desc + 14u);
    if (peer_entry == 0) {
        flags = (em_read16(em_map(0x1000u) + desc + 4u) >> 6) & 1u;
        copy_address(rx.peer, rx.packet);
        copy_address(rx.peer_rpa, (const uint8_t[6]){0});
    } else {
        rom_copy(rx.peer, (const void *)em_map((uint16_t)(peer_entry + 24u)),
                 sizeof rx.peer);

        uint32_t entry_offset = resolving_index(peer_entry) * 52u;
        flags = resolving_flags(entry_offset) & 1u;

        if ((resolving_flags(entry_offset) & 0x0002u) != 0 &&
            (resolving_flags(entry_offset) & 0x0008u) != 0 &&
            ((address_compare_fn)(uintptr_t)r_modules_funcs_p[0])
                (rx.packet, rx.peer) == 0) {
            flags |= 2u;
            copy_address(rx.peer_rpa, rx.packet);
        } else {
            if ((resolving_flags(entry_offset) & 0x0002u) != 0 &&
                (resolving_flags(entry_offset) & 0x0800u) == 0)
                adv_assert(2091u);
            copy_address(rx.peer_rpa, (const uint8_t[6]){0});
        }
    }

    uint32_t adv_offset = (uint32_t)(uintptr_t)arg * 90u;
    if ((em_read16(em_map(0x0400u) + adv_offset + 20u) & 4u) == 0) {
        copy_address(rx.local_rpa, (const uint8_t[6]){0});
    } else {
        uint16_t local_entry = em_read16(em_map(0x0400u) + adv_offset + 44u);
        uint32_t index = resolving_index(local_entry);
        uint32_t entry_offset = index * 52u;

        if (index > 9u)
            adv_assert(2114u);
        if ((resolving_flags(entry_offset) & 0x0020u) == 0)
            adv_assert(2115u);
        if ((resolving_flags(entry_offset) & 0x0080u) == 0)
            adv_assert(2116u);

        rom_copy(rx.local_rpa,
                 (const void *)em_map((uint16_t)(0x0c8eu + entry_offset)),
                 sizeof rx.local_rpa);
    }

    ((connect_post_fn)(uintptr_t)r_ip_funcs_p[478])
        (arg, rx.packet, rx.peer, rx.peer_rpa, rx.local_rpa, flags);
    return 1;
}
