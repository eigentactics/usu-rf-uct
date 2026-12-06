/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile lld_sync_env[];
extern const volatile uint8_t *volatile p_lld_env;
extern const volatile uint16_t lld_exp_sync_pos_tab[];
extern const volatile uint8_t sdk_cfg_priv_opts[];

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
/* The original forwards the logger's a0 on both return paths. */
extern uint32_t r_ble_log_internal_x2(uint32_t tag, uint32_t arg1,
                                      uint32_t arg2);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);

/* The listing does not include the contents of .LC0. Override this
 * for assertion diagnostics if the exact string is available. */
#ifndef LLD_SYNC_ASSERT_FILE
#define LLD_SYNC_ASSERT_FILE "lld_sync.c"
#endif

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static uint16_t load16(uintptr_t address)
{
    return *(const volatile u16_alias *)address;
}

static void store16(uintptr_t address, uint16_t value)
{
    *(volatile u16_alias *)address = value;
}

static void store32(uintptr_t address, uint32_t value)
{
    *(volatile u32_alias *)address = value;
}

static uintptr_t rx_descriptor(uint32_t slot)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(UINT32_C(0x1000));
    return base + 20u * slot;
}

static int32_t signed16(uint16_t bits)
{
    return (int32_t)(bits ^ 0x8000u) - 32768;
}

uint32_t r_lld_sync_process_pkt_rx_aux_sync_ind(uint32_t sync_index,
                                               uint32_t rx_ok)
{
    volatile uint8_t *sync = lld_sync_env[sync_index];
    uintptr_t sync_addr = (uintptr_t)sync;
    uint32_t slot = p_lld_env[216];
    uint16_t status = load16(rx_descriptor(slot) + 2u);
    uint32_t log_context = (sync_index << 16) | (slot << 24);
    uint32_t log_result =
        r_ble_log_internal_x2(UINT32_C(0x20a50155),
                             log_context | status, rx_ok);

    if (rx_ok == 0 || (status & 1u) != 0)
        return log_result;

    slot = p_lld_env[216];
    uint16_t clock_hi = load16(rx_descriptor(slot) + 10u);
    if ((clock_hi & 0xf000u) != 0)
        r_assert_err(0, LLD_SYNC_ASSERT_FILE, 1000);

    slot = p_lld_env[216];
    uint16_t clock_lo = load16(rx_descriptor(slot) + 8u);
    uint32_t raw_clock = ((uint32_t)clock_hi << 16) | clock_lo;

    slot = p_lld_env[216];
    uintptr_t desc = rx_descriptor(slot);
    uint8_t phy = sync[88];
    uint16_t expected_pos = lld_exp_sync_pos_tab[phy];
    uint16_t rx_fine = load16(desc + 12u);
    uint16_t fine_bits = (uint16_t)(624 - 2 * (int32_t)expected_pos
                                  - (int32_t)(rx_fine & 0x03ffu));

    uint8_t options = sdk_cfg_priv_opts[60];
    if ((options & 4u) != 0 && (phy == 2u || phy == 3u)) {
        uint16_t correction = load16((uintptr_t)sdk_cfg_priv_opts + 62u);
        fine_bits = (uint16_t)((uint32_t)fine_bits - 2u * correction);
    }

    int32_t fine = signed16(fine_bits);
    if ((uint16_t)(fine + 1249) > 1873u)
        r_assert_err(0, LLD_SYNC_ASSERT_FILE, 418);

    uint32_t adjusted_clock = raw_clock;
    while (fine < 0) {
        fine += 625;
        adjusted_clock = (adjusted_clock - 1u) & UINT32_C(0x0fffffff);
    }

    uint16_t log_field = load16(sync_addr + 74u);
    sync[84] = 0;
    store16(sync_addr + 72u, (uint16_t)fine);
    store32(sync_addr + 56u, raw_clock);
    store32(sync_addr + 68u, adjusted_clock);
    store16(sync_addr + 82u, 0);

    return r_ble_log_internal_x2(UINT32_C(0x20450156), raw_clock,
                                 log_context | log_field);
}
