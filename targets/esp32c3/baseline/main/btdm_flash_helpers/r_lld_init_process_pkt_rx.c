/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint8_t *volatile lld_init_env;
extern volatile uint8_t *volatile p_lld_env;

extern uint32_t r_lld_rxdesc_check_hack(uint32_t);
extern void r_lld_rxdesc_free(void);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern const volatile uint8_t *r_sdk_config_get_opts_ext(void);
extern void r_lld_init_process_pkt_rx_adv_ind_or_direct_ind(uint32_t, uint32_t);
extern void r_lld_init_process_pkt_rx_adv_ext_ind(uint32_t, uint32_t);
extern void r_lld_init_process_pkt_rx_aux_connect_rsp(uint32_t, uint32_t);
extern uint32_t r_assert_err(const char *, const char *, uint32_t);

/* init_rx_aux_data (.LANCHOR1) and .LC0 ("lld_init.c") of lld_init.o,
   exported by the archive rewrite. */
extern volatile uint32_t lld_init_pkt_rx_anchor1 __asm__("w59_lld_init_LANCHOR1");
extern const char lld_init_pkt_rx_assert_file[] __asm__("w59_lld_init_LC0");

typedef uintptr_t alias_uintptr_t __attribute__((__may_alias__));
typedef uint16_t alias_uint16_t __attribute__((__may_alias__));

static uint16_t load_halfword(uintptr_t address)
{
    return *(const volatile alias_uint16_t *)address;
}

static uint16_t load_rx_halfword(uint32_t byte_offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(0x1000u);
    return load_halfword(base + byte_offset);
}

uint32_t r_lld_init_process_pkt_rx(uint32_t activity)
{
    volatile uint8_t *const table = lld_init_env;
    if (table == 0)
        return r_assert_err(0, lld_init_pkt_rx_assert_file, 972u);

    uintptr_t slot = (uintptr_t)table + (activity << 2);
    volatile uint8_t *const env =
        (volatile uint8_t *)*(const volatile alias_uintptr_t *)slot;
    if (env == 0)
        return r_assert_err(0, lld_init_pkt_rx_assert_file, 972u);

    for (;;) {
        uint32_t ready = r_lld_rxdesc_check_hack(env[82]);
        if (ready == 0u) {
            uint8_t state = env[61];
            if (state == 2u || (env[80] == 0u && state == 1u))
                env[61] = 0;
            return ready;
        }

        uint32_t rx_index = p_lld_env[216];
        uint32_t offset = 20u * rx_index;
        uintptr_t rx_base = r_emi_get_mem_addr_by_offset(0x1000u);
        uint32_t desc_index = env[82];
        uint16_t status = load_halfword(rx_base + offset + 2u);

        uintptr_t desc_base = r_emi_get_mem_addr_by_offset(0x400u);
        (void)load_halfword(desc_base + 90u * desc_index);

        uint16_t header_high = load_rx_halfword(offset + 6u);
        uint16_t header = load_rx_halfword(offset + 4u);
        uint32_t tag = (uint32_t)load_rx_halfword(offset + 6u) >> 14;
        tag |= tag << 4;

        uint32_t clock_hi = load_rx_halfword(offset + 10u);
        uint32_t clock_lo = load_rx_halfword(offset + 8u);
        uint32_t clock = (clock_hi << 16) | clock_lo;
        uint32_t fine = load_rx_halfword(offset + 12u) & 0x3ffu;
        uint32_t timestamp =
            (uint32_t)(((uint64_t)clock * 625u +
                        (uint16_t)(624u - fine)) >> 1);

        uint32_t field;
        if (env[61] != 0u || (header & 0xfu) == 8u)
            field = lld_init_pkt_rx_anchor1;
        else
            field = (uint32_t)header_high >> 8;
        field &= 0x3fu;

        rx_base = r_emi_get_mem_addr_by_offset(0x1000u);
        uint32_t log_index = env[82];
        uint32_t log_header = load_halfword(rx_base + offset + 4u);
        r_ble_log_internal_x3(
            0x20820005u, timestamp, (log_header << 16) | status,
            log_index | (rx_index << 8) | (field << 16) | (tag << 24));

        if ((status & 0x603du) == 0u && table[80] == 0u) {
            uint8_t pdu = (uint8_t)load_rx_halfword(offset + 4u);
            uint16_t packet_arg = load_rx_halfword(offset + 18u);
            env[80] = 1;

            if ((pdu & 0x0eu) == 0u) {
                r_lld_init_process_pkt_rx_adv_ind_or_direct_ind(activity,
                                                                packet_arg);
            } else if (r_sdk_config_get_opts_ext()[24] != 0u) {
                uint16_t flags = load_rx_halfword(offset + 16u);
                uint8_t type = pdu & 0x0fu;
                if (type == 7u && (flags & 0x40u) != 0u)
                    r_lld_init_process_pkt_rx_adv_ext_ind(activity, packet_arg);
                else if (type == 8u)
                    r_lld_init_process_pkt_rx_aux_connect_rsp(activity,
                                                              packet_arg);
            }
        }

        r_lld_rxdesc_free();
    }
}
