/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

typedef uint32_t (*rx_hook_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);
typedef uint32_t (*rx_base_fn)(uint32_t);
typedef void (*rx_handler_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*rx_diag_fn)(uint32_t, const char *, uint32_t);

static uint16_t read_rx_word(uint32_t offset)
{
    uint32_t base = ((rx_base_fn)r_plf_funcs_p[188u / 4u])(0x1000u);
    return *(const volatile u16_alias *)(uintptr_t)(base + offset);
}

static void rx_diagnostic(uint32_t line)
{
    ((rx_diag_fn)r_plf_funcs_p[8u / 4u])(0u, "lld_scan.c", line);
}

uint32_t r_lld_scan_process_pkt_rx_ext_adv(uint32_t a0, uint32_t a1,
                                         uint32_t a2, uint32_t a3)
{
    if (a1 <= 6u)
        return a0;

    uint32_t result =
        ((rx_hook_fn)r_ip_funcs_p[2040u / 4u])(1u, a0, a1, a2, a3);
    if (result != 0u)
        return result;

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
        rx_diagnostic(0x86au);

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

    uint32_t state = env[61];
    if (state <= 3u)
        ((rx_handler_fn)r_ip_funcs_p[1040u / 4u + state])(a0, a1, a2, a3);
    else
        rx_diagnostic(0x891u);

    return ((rx_hook_fn)r_ip_funcs_p[2040u / 4u])(0u, a0, a1, a2, a3);
}
