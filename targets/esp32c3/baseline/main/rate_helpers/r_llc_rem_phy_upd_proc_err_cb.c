/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

static const char phy_upd_source_file[]
    __asm__("r_llc_rem_phy_upd_source_file") __attribute__((used)) =
        "llc_phy_upd.c";

/* When a1 is zero, the ROM ABI supplies a byte pointer in a2 even
   though the public prototype lists only two arguments. */
__attribute__((naked))
uint32_t r_llc_rem_phy_upd_proc_err_cb(uint32_t, uint32_t)
{
    __asm__(
        "beqz a1, 1f\n\t"
        "addi a5, a1, -1\n\t"
        "andi a5, a5, 255\n\t"
        "li a4, 2\n\t"
        "bgeu a4, a5, 2f\n\t"

        "lui a5, %hi(r_plf_funcs_p)\n\t"
        "lw a5, %lo(r_plf_funcs_p)(a5)\n\t"
        "lui a2, %hi(r_llc_rem_phy_upd_source_file)\n\t"
        "li a3, 978\n\t"
        "lw a5, 12(a5)\n\t"
        "addi a2, a2, %lo(r_llc_rem_phy_upd_source_file)\n\t"
        "jr a5\n\t"

        "1:\n\t"
        "lui a5, %hi(r_ip_funcs_p)\n\t"
        "lw a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "lbu a2, 0(a2)\n\t"
        "lw a5, 1616(a5)\n\t"
        "jr a5\n\t"

        "2:\n\t"
        "ret\n\t"
    );
}
