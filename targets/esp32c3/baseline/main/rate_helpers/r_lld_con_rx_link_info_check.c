/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*call1_t)(uint32_t);
typedef uint32_t (*call4_t)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*report_t)(uint32_t, const char *, uint32_t);

static uint16_t load16(uint32_t addr)
{
    return *(const volatile alias_u16 *)(uintptr_t)addr;
}

static uint32_t load32(uint32_t addr)
{
    return *(const volatile alias_u32 *)(uintptr_t)addr;
}

static void store16(uint32_t addr, uint16_t value)
{
    *(volatile alias_u16 *)(uintptr_t)addr = value;
}

uint32_t r_lld_con_rx_link_info_check(uint32_t link_id, uint32_t env)
{
    uint32_t index = ((const volatile uint8_t *)p_lld_env)[216];

    /* The return register retains the result of the last indirect call. */
    uint32_t result = ((call1_t)r_plf_funcs_p[47])(4096u);
    uint16_t flags = load16(env + 132u);
    uint16_t link_info = load16(result + 20u * index + 4u);

    if ((flags & 2u) == 0u) {
        store16(env + 132u, (uint16_t)(flags | 2u));

        if ((flags & 1u) != 0u) {
            uint32_t msg = ((call4_t)r_modules_funcs_p[50])(
                531u, (link_id << 8) | 1u, 255u, 2u);
            uint32_t divisor = load32(env + 100u) >> 1;
            uint32_t dividend = load32(env + 84u) >> 1;

            if (divisor == 0u)
                ((report_t)r_plf_funcs_p[2])(0u, "lld_con.c", 148u);

            /* RV32 REMU returns the dividend when the divisor is zero. */
            uint32_t remainder = divisor ? dividend % divisor : dividend;
            call1_t send = (call1_t)((void *volatile *)r_modules_funcs_p)[56];
            store16(msg, (uint16_t)remainder);
            result = send(msg);
        }
    } else if ((flags & 1u) != 0u && (load32(env + 100u) >> 1) == 0u) {
        result = ((report_t)r_plf_funcs_p[2])(0u, "lld_con.c", 148u);
    }

    flags = load16(env + 132u);
    if ((flags & 0x402u) == 2u && (link_info & 4u) != 0u)
        store16(env + 132u, (uint16_t)(flags | 0x400u));

    return result;
}
