/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *p_lld_env;

extern uint8_t *r_emi_get_mem_addr_by_offset(uint16_t offset);
extern uint32_t r_co_nb_good_le_channels(const uint8_t *channel_map);
extern int r_co_bdaddr_compare(const uint8_t *left, const uint8_t *right);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_ble_log_internal_hex(uint32_t tag, uint32_t length,
                                   const uint8_t *data);
extern void r_lld_adv_pkt_rx_connect_post(uint32_t activity,
                                         uint8_t *packet,
                                         uint8_t *peer_addr,
                                         uint8_t *peer_rpa,
                                         uint8_t *local_rpa,
                                         uint32_t flags);

/* Keep the original external memcpy calls even with builtins enabled. */
extern void *external_memcpy(void *dst, const void *src, size_t size)
    __asm__("memcpy");

/* The disassembly does not include the bytes of .LC0. */
#ifndef LLD_ADV_ASSERT_FILE
#define LLD_ADV_ASSERT_FILE "lld_adv.c"
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

enum {
    RX_DESC_BASE = 0x1000,
    RX_DESC_SIZE = 20,
    ACTIVITY_BASE = 0x400,
    ACTIVITY_SIZE = 90,
    RAL_BASE = 0xc60,
    RAL_ENTRY_SIZE = 52
};

static uint16_t em_read16(uint16_t base, uint32_t displacement)
{
    uintptr_t addr = (uintptr_t)r_emi_get_mem_addr_by_offset(base);
    return *(const volatile alias_u16 *)(addr + displacement);
}

static uint16_t packet_read16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static uint8_t ral_index(uint16_t offset)
{
    return (uint8_t)(((uint32_t)offset - (uint32_t)RAL_BASE) /
                     RAL_ENTRY_SIZE);
}

static void copy_addr(uint8_t *dst, const uint8_t *src)
{
    *(alias_u32 *)dst = *(const alias_u32 *)src;
    *(alias_u16 *)(dst + 4) = *(const alias_u16 *)(src + 4);
}

static void clear_addr(uint8_t *dst)
{
    *(alias_u32 *)dst = 0;
    *(alias_u16 *)(dst + 4) = 0;
}

bool r_lld_adv_pkt_rx_connect_ind(uint32_t activity)
{
    struct {
        _Alignas(4) uint8_t peer_addr[6];
        _Alignas(4) uint8_t peer_rpa[6];
        _Alignas(4) uint8_t local_rpa[6];
        _Alignas(4) uint8_t packet[34];
    } buf;
    const uint32_t rx_index = ((const volatile uint8_t *)p_lld_env)[216];
    const uint32_t desc = rx_index * RX_DESC_SIZE;
    uint32_t flags;

    if ((em_read16(RX_DESC_BASE, desc + 4) & 15u) != 5u) {
        r_assert_err(0, LLD_ADV_ASSERT_FILE, 2040);
        return false;
    }

    uint16_t packet_offset = em_read16(RX_DESC_BASE, desc + 18);
    const uint8_t *packet_src = r_emi_get_mem_addr_by_offset(packet_offset);
    external_memcpy(buf.packet, packet_src, sizeof buf.packet);

    uint32_t timeout = packet_read16(buf.packet + 26);
    if ((uint16_t)(timeout - 10u) > 0xc76u)
        goto invalid_packet;

    uint32_t interval = packet_read16(buf.packet + 22);
    if ((uint16_t)(interval - 6u) > 0xc7au)
        goto invalid_packet;

    uint32_t latency = packet_read16(buf.packet + 24);
    if (latency > 499u || (latency + 1u) * interval >= 4u * timeout)
        goto invalid_packet;

    if (r_co_nb_good_le_channels(buf.packet + 28) <= 1u)
        goto invalid_packet;
    if ((buf.packet[32] & 0xe0u) != 0)
        goto invalid_packet;
    if ((uint8_t)((buf.packet[33] & 31u) - 5u) > 11u)
        goto invalid_packet;

    interval = packet_read16(buf.packet + 22);
    if (packet_read16(buf.packet + 20) > interval)
        goto invalid_packet;

    uint32_t window_size = buf.packet[19];
    if (window_size == 0 || window_size > (interval > 9u ? 8u : interval - 1u))
        goto invalid_packet;

    uint16_t peer_entry = em_read16(RX_DESC_BASE, desc + 14);
    if (peer_entry != 0) {
        const uint8_t *peer_src =
            r_emi_get_mem_addr_by_offset((uint16_t)(peer_entry + 24u));
        external_memcpy(buf.peer_addr, peer_src, sizeof buf.peer_addr);

        uint32_t ral_disp = (uint32_t)ral_index(peer_entry) * RAL_ENTRY_SIZE;
        flags = em_read16(RAL_BASE, ral_disp) & 1u;

        if ((em_read16(RAL_BASE, ral_disp) & 0x002u) != 0 &&
            (em_read16(RAL_BASE, ral_disp) & 0x008u) != 0 &&
            r_co_bdaddr_compare(buf.packet, buf.peer_addr) == 0) {
            flags |= 2u;
            copy_addr(buf.peer_rpa, buf.packet);
        } else {
            if ((em_read16(RAL_BASE, ral_disp) & 0x002u) != 0 &&
                (em_read16(RAL_BASE, ral_disp) & 0x800u) == 0)
                r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x82b);
            clear_addr(buf.peer_rpa);
        }
    } else {
        flags = (em_read16(RX_DESC_BASE, desc + 4) >> 6) & 1u;
        copy_addr(buf.peer_addr, buf.packet);
        clear_addr(buf.peer_rpa);
    }

    uint32_t activity_disp = activity * ACTIVITY_SIZE;
    if ((em_read16(ACTIVITY_BASE, activity_disp + 20) & 0x004u) != 0) {
        uint16_t local_entry = em_read16(ACTIVITY_BASE, activity_disp + 44);
        uint32_t index = ral_index(local_entry);
        if (index > 9u)
            r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x842);

        uint32_t ral_disp = index * RAL_ENTRY_SIZE;
        if ((em_read16(RAL_BASE, ral_disp) & 0x020u) == 0)
            r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x843);
        if ((em_read16(RAL_BASE, ral_disp) & 0x080u) == 0)
            r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x844);

        const uint8_t *local_src =
            r_emi_get_mem_addr_by_offset((uint16_t)(0xc8eu + ral_disp));
        external_memcpy(buf.local_rpa, local_src, sizeof buf.local_rpa);
    } else {
        clear_addr(buf.local_rpa);
    }

    r_lld_adv_pkt_rx_connect_post(activity, buf.packet, buf.peer_addr,
                                  buf.peer_rpa, buf.local_rpa, flags);
    return true;

invalid_packet:
    r_ble_log_internal_x1(0x80a000dfu, (rx_index << 8) | activity);
    r_ble_log_internal_hex(0x80a000e0u, sizeof buf.packet, buf.packet);
    return false;
}
