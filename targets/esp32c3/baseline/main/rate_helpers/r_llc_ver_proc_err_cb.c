/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

static const char ver_proc_err_file[]
    __asm__("ver_proc_err_file") __attribute__((used, aligned(4))) =
    "llc_ver_exch.c";

/* The zero-selector path consumes the incoming a2 even though the
   public prototype names only a0 and a1. */
__attribute__((naked))
uint32_t r_llc_ver_proc_err_cb(uint32_t link_id, uint32_t selector)
{
    __asm__(
        "beqz a1, 1f\n"
        "addi a5, a1, -1\n"
        "andi a5, a5, 255\n"
        "li a4, 2\n"
        "bgeu a4, a5, 2f\n"

        "lui a5, %hi(r_plf_funcs_p)\n"
        "lw a5, %lo(r_plf_funcs_p)(a5)\n"
        "lui a2, %hi(ver_proc_err_file)\n"
        "li a3, 229\n"
        "lw a5, 12(a5)\n"
        "addi a2, a2, %lo(ver_proc_err_file)\n"
        "jr a5\n"

        "1:\n"
        "lui a5, %hi(r_ip_funcs_p)\n"
        "lw a5, %lo(r_ip_funcs_p)(a5)\n"
        "lbu a1, 0(a2)\n"
        "lw a5, 1576(a5)\n"
        "jr a5\n"

        "2:\n"
        "ret\n"
    );
}
