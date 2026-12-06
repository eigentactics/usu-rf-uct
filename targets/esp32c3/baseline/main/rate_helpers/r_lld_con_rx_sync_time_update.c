/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *sdk_cfg_priv_opts;
extern uint8_t lld_exp_sync_pos_tab[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*exchange_base_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef void (*connection_fn)(uint32_t);
typedef uint32_t (*sync_update_fn)(uint32_t, uint32_t);

static uint32_t exchange_base(void)
{
    return ((exchange_base_fn)r_plf_funcs_p[188 / 4])(0x1000u);
}

static void report_assertion(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0u, "lld_con.c", line);
}

static int32_t signed_halfword(uint16_t bits)
{
    return (int32_t)bits - ((bits & 0x8000u) ? 65536 : 0);
}

uint32_t r_lld_con_rx_sync_time_update(uint32_t arg0, uint32_t arg1)
{
    volatile uint8_t *con = (volatile uint8_t *)(uintptr_t)arg1;
    const volatile uint8_t *lld = (const volatile uint8_t *)p_lld_env;
    uint32_t entry_offset = 20u * lld[216];
    volatile alias_u16 *flags_ptr = (volatile alias_u16 *)(con + 132);
    uint32_t early_return = arg0;
    uint32_t sync_time = 0;

    if (*flags_ptr & 1u) {
        uint32_t base = exchange_base();
        uint16_t high = *(const volatile alias_u16 *)
            (uintptr_t)(base + entry_offset + 10u);

        if (high & 0xf000u)
            report_assertion(1000u);

        early_return = exchange_base();
        uint16_t low = *(const volatile alias_u16 *)
            (uintptr_t)(early_return + entry_offset + 8u);
        sync_time = ((uint32_t)high << 16) | low;
        *(volatile alias_u32 *)(con + 80) = sync_time;
    }

    uint16_t flags = *flags_ptr;
    if (flags & 0x100u)
        return early_return;

    *flags_ptr = (uint16_t)(flags | 0x100u);

    if (!(flags & 1u)) {
        *(volatile alias_u32 *)(con + 80) =
            *(const volatile alias_u32 *)(con + 72);
    } else {
        uint32_t base = exchange_base();
        uint16_t rx_fine = *(const volatile alias_u16 *)
            (uintptr_t)(base + entry_offset + 12u);
        uint8_t rate = con[147];
        uint16_t expected = *(const volatile alias_u16 *)
            (lld_exp_sync_pos_tab + 2u * rate);

        uint16_t fine_bits =
            (uint16_t)(624u - 2u * expected - (rx_fine & 0x3ffu));

        /* The offsets are relative to the symbol itself, not its value. */
        uintptr_t cfg = (uintptr_t)&sdk_cfg_priv_opts;
        if ((*(const volatile uint8_t *)(cfg + 60u) & 1u) &&
            (uint8_t)(rate - 2u) <= 1u) {
            uint16_t adjustment =
                *(const volatile alias_u16 *)(cfg + 62u);
            fine_bits = (uint16_t)(fine_bits - 2u * adjustment);
        }

        int32_t fine = signed_halfword(fine_bits);
        if ((uint16_t)(fine + 1249) > 1873u)
            report_assertion(2506u);

        while (fine < 0) {
            fine += 625;
            sync_time = (sync_time - 1u) & 0x0fffffffu;
        }

        if (con[70] == 1u && con[66] != 0u) {
            void **ip = r_ip_funcs_p;
            con[67] = 1u;
            ((connection_fn)ip[980 / 4])(arg0);
        }

        *(volatile alias_u16 *)(con + 110) = (uint16_t)fine;
        *(volatile alias_u32 *)(con + 72) = sync_time;
        *(volatile alias_u32 *)(con + 84) = sync_time;
    }

    return ((sync_update_fn)r_ip_funcs_p[920 / 4])(arg0, arg1);
}
