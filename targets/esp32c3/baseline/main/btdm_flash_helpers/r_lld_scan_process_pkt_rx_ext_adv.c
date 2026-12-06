/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Flash-only body (libbtdm_app_flash.a lld_scan.o). The IRAM build's body
 * (rate_helpers/) calls the r_ip_funcs_p[510] rx hook before and after the
 * PDU handler; the flash retail body has no hook call and tail-calls the
 * handler for the scan state directly (flash_slot_audit.py). */
extern uint8_t lld_scan_env[];

extern uint32_t r_emi_get_mem_addr_by_offset(uint32_t);
extern uint32_t r_assert_err(uint32_t, const char *, uint32_t);
extern uint32_t r_lld_scan_process_pkt_rx_ext_adv_ind(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_scan_process_pkt_rx_aux_adv_ind(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_scan_process_pkt_rx_aux_scan_rsp(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_scan_process_pkt_rx_aux_chain_ind(uint32_t, uint32_t, uint32_t, uint32_t);

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static uint16_t read_rx_word(uint32_t offset)
{
    uint32_t base = r_emi_get_mem_addr_by_offset(0x1000u);
    return *(const volatile u16_alias *)(uintptr_t)(base + offset);
}

uint32_t r_lld_scan_process_pkt_rx_ext_adv(uint32_t a0, uint32_t a1,
                                         uint32_t a2, uint32_t a3)
{
    if (a1 <= 6u)
        return a0;

    uint32_t env_base = *(const u32_alias *)(const void *)lld_scan_env;
    uint32_t env_addr =
        *(const u32_alias *)(uintptr_t)(env_base + 4u * a0);
    volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)env_addr;
    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)a3;
    uint32_t desc = 20u * a2;

    uint32_t ext_len = read_rx_word(desc + 16u) & 63u;
    out[0] = (uint8_t)ext_len;

    uint32_t pdu_len = (uint32_t)read_rx_word(desc + 4u) >> 8;
    if (ext_len >= pdu_len)
        r_assert_err(0u, "lld_scan.c", 0x86au);

    ext_len = out[0];
    out[4] = ext_len != 0u ? (uint8_t)(ext_len - 1u) : 0u;

    pdu_len = (uint32_t)read_rx_word(desc + 4u) >> 8;
    ext_len = out[0];
    out[5] = (uint8_t)(pdu_len - ext_len - 1u);
    env[62] = 0u;

    if (ext_len != 0u) {
        uint16_t header = read_rx_word(desc + 16u);
        *(volatile u16_alias *)(out + 6) = header;
    }

    switch (env[61]) {
    case 0:
        return r_lld_scan_process_pkt_rx_ext_adv_ind(a0, a1, a2, a3);
    case 1:
        return r_lld_scan_process_pkt_rx_aux_adv_ind(a0, a1, a2, a3);
    case 2:
        return r_lld_scan_process_pkt_rx_aux_scan_rsp(a0, a1, a2, a3);
    case 3:
        return r_lld_scan_process_pkt_rx_aux_chain_ind(a0, a1, a2, a3);
    default:
        return r_assert_err(0u, "lld_scan.c", 0x891u);
    }
}
