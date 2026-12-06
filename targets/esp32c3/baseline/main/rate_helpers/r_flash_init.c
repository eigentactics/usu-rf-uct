/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t flash_env[12] __attribute__((aligned(4)));
extern uint8_t *vflash_mem;
extern void **r_plf_funcs_p;

/* The instruction reads byte 9 of the symbol itself, not of a pointee. */
extern const uint8_t sdk_cfg_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");

uint32_t r_flash_init(void)
{
    uint8_t *mem = vflash_mem;
    const uint8_t enabled = sdk_cfg_priv_opts_bytes[9];
    const uint32_t base = (uint32_t)(uintptr_t)mem;
    const uint32_t zero = 0;

    __builtin_memcpy(flash_env, &base, sizeof base);
    __builtin_memcpy(flash_env + 4, &zero, sizeof zero);
    flash_env[8] = 0;

    if (enabled == 0)
        return base;

    memset(mem, 255, 2048);

    /*
     * Keep the original register handoff between the two callbacks without
     * assuming C prototypes for the platform table entries.
     */
    register uintptr_t a0 __asm__("a0") = (uintptr_t)(flash_env + 8);
    __asm__ volatile (
        "lw a5, 0(%[table_slot])\n\t"
        "li a1, 0\n\t"
        "lw a5, 108(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "lw a5, 0(%[table_slot])\n\t"
        "lw a5, 84(a5)\n\t"
        "jalr ra, 0(a5)"
        : "+&r"(a0)
        : [table_slot] "r"(&r_plf_funcs_p)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return (uint32_t)a0;
}
