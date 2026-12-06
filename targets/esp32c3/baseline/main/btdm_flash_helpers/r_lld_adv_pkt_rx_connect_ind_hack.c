/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *p_lld_env;
extern uint16_t g_ble_con_interval_min;

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t first,
                                 uint32_t second);
extern void r_ble_log_internal_hex(uint32_t tag, uint32_t length,
                                  uint8_t *data);
extern uint8_t *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern uint32_t r_lld_adv_utils_verify_aa(uint32_t access_address);
extern uint32_t r_co_nb_good_le_channels(uint8_t *channel_map);
extern uint32_t r_co_bdaddr_compare(const uint8_t *first,
                                   const uint8_t *second);
extern void r_lld_adv_pkt_rx_connect_post(uint32_t activity, uint8_t *packet,
                                         uint8_t *peer, uint8_t *peer_rpa,
                                         uint8_t *local_rpa, uint32_t flags);

/* Keep the original external memcpy calls even for fixed-size copies. */
extern void *lld_adv_memcpy(void *dst, const void *src, size_t n)
    __asm__("memcpy");

/*
 * The listing does not include the bytes of .LC0. Override this macro with
 * the original string literal to reproduce assertion diagnostics exactly.
 */
#ifndef LLD_ADV_ASSERT_FILE
#define LLD_ADV_ASSERT_FILE "lld_adv.c"
#endif

enum {
    RX_BASE = 0x1000,
    RX_STRIDE = 20,
    ACTIVITY_BASE = 0x400,
    ACTIVITY_STRIDE = 90,
    RESOLVING_LIST_BASE = 0xc60,
    RESOLVING_LIST_STRIDE = 52
};

static uint16_t emi_read16(uint32_t base_offset, uint32_t displacement)
{
    uintptr_t base = (uintptr_t)r_emi_get_mem_addr_by_offset(base_offset);
    return *(const volatile uint16_t *)(base + displacement);
}

static uint16_t read_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t read_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void copy_address(uint8_t *dst, const uint8_t *src)
{
    dst[0] = src[0];
    dst[1] = src[1];
    dst[2] = src[2];
    dst[3] = src[3];
    dst[4] = src[4];
    dst[5] = src[5];
}

static void clear_address(uint8_t *dst)
{
    dst[0] = dst[1] = dst[2] = dst[3] = dst[4] = dst[5] = 0;
}

static uint8_t resolving_list_index(uint16_t offset)
{
    return (uint8_t)(((uint32_t)offset - RESOLVING_LIST_BASE) /
                     RESOLVING_LIST_STRIDE);
}

uint32_t r_lld_adv_pkt_rx_connect_ind_hack(uint32_t activity)
{
    _Alignas(4) uint8_t packet[34];
    _Alignas(4) uint8_t peer[6];
    _Alignas(4) uint8_t peer_rpa[6];
    _Alignas(4) uint8_t local_rpa[6];

    uint32_t rx_index = p_lld_env[216];
    uint32_t rx_entry = rx_index * RX_STRIDE;
    uint32_t log_value = (rx_index << 8) | activity;
    uint32_t flags;

    r_ble_log_internal_x1(0x40a000e1u, log_value);
    if ((emi_read16(RX_BASE, rx_entry + 4) & 0x0fu) != 5u) {
        r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x86au);
        return 0;
    }

    uint16_t packet_offset = emi_read16(RX_BASE, rx_entry + 18);
    lld_adv_memcpy(packet, r_emi_get_mem_addr_by_offset(packet_offset),
                   sizeof packet);
    r_ble_log_internal_hex(0x20a000e2u, sizeof packet, packet);

    uint32_t aa = read_le32(packet + 12);
    if ((uint16_t)aa == (aa >> 16)) {
        r_ble_log_internal_x2(0x80a000e3u, aa, log_value);
        return 0;
    }
    if (r_sdk_config_get_opts_ext()[36] != 0 &&
        r_lld_adv_utils_verify_aa(aa) == 0) {
        r_ble_log_internal_x2(0x80a000e4u, aa, log_value);
        return 0;
    }

    uint32_t timeout = read_le16(packet + 26);
    if ((uint16_t)(timeout - 10u) > 0xc76u)
        goto invalid_parameters;

    uint32_t interval = read_le16(packet + 22);
    if (interval < g_ble_con_interval_min || interval > 3200u)
        goto invalid_parameters;

    uint32_t latency = read_le16(packet + 24);
    if (latency > 499u || (latency + 1u) * interval >= 4u * timeout)
        goto invalid_parameters;

    if (r_co_nb_good_le_channels(packet + 28) <= 1u)
        goto invalid_parameters;
    if ((packet[32] & 0xe0u) != 0)
        goto invalid_parameters;
    if ((uint8_t)((packet[33] & 0x1fu) - 5u) > 11u)
        goto invalid_parameters;

    interval = read_le16(packet + 22);
    if (read_le16(packet + 20) > interval)
        goto invalid_parameters;

    uint32_t window_size = packet[19];
    uint32_t max_window_size = interval <= 9u ? interval - 1u : 8u;
    if (window_size == 0 || (int32_t)window_size > (int32_t)max_window_size)
        goto invalid_parameters;

    uint16_t peer_offset = emi_read16(RX_BASE, rx_entry + 14);
    if (peer_offset == 0) {
        flags = (emi_read16(RX_BASE, rx_entry + 4) >> 6) & 1u;
        copy_address(peer, packet);
        clear_address(peer_rpa);
    } else {
        lld_adv_memcpy(
            peer, r_emi_get_mem_addr_by_offset((uint16_t)(peer_offset + 24u)),
            sizeof peer);

        uint32_t entry =
            (uint32_t)resolving_list_index(peer_offset) * RESOLVING_LIST_STRIDE;
        flags = emi_read16(RESOLVING_LIST_BASE, entry) & 1u;
        if ((emi_read16(RESOLVING_LIST_BASE, entry) & 0x02u) != 0 &&
            (emi_read16(RESOLVING_LIST_BASE, entry) & 0x08u) != 0 &&
            r_co_bdaddr_compare(packet, peer) == 0) {
            flags |= 2u;
            copy_address(peer_rpa, packet);
        } else {
            if ((emi_read16(RESOLVING_LIST_BASE, entry) & 0x02u) != 0 &&
                (emi_read16(RESOLVING_LIST_BASE, entry) & 0x0800u) == 0)
                r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x8a2u);
            clear_address(peer_rpa);
        }
    }

    uint32_t activity_entry = activity * ACTIVITY_STRIDE;
    if ((emi_read16(ACTIVITY_BASE, activity_entry + 20) & 0x04u) == 0) {
        clear_address(local_rpa);
    } else {
        uint16_t local_offset = emi_read16(ACTIVITY_BASE, activity_entry + 44);
        uint32_t index = resolving_list_index(local_offset);
        uint32_t entry = index * RESOLVING_LIST_STRIDE;

        if (index > 9u)
            r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x8b6u);
        if ((emi_read16(RESOLVING_LIST_BASE, entry) & 0x20u) == 0)
            r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x8b7u);
        if ((emi_read16(RESOLVING_LIST_BASE, entry) & 0x80u) == 0)
            r_assert_err(0, LLD_ADV_ASSERT_FILE, 0x8b8u);

        lld_adv_memcpy(
            local_rpa, r_emi_get_mem_addr_by_offset((uint16_t)(0xc8eu + entry)),
            sizeof local_rpa);
    }

    r_lld_adv_pkt_rx_connect_post(activity, packet, peer, peer_rpa, local_rpa,
                                 flags);
    return 1;

invalid_parameters:
    r_ble_log_internal_x1(0x80a000e5u, log_value);
    r_ble_log_internal_hex(0x80a000e6u, sizeof packet, packet);
    return 0;
}
