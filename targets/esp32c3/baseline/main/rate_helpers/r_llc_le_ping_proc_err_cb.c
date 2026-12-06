/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

static const char ping_source_file[]
    __asm__("llc_le_ping_err_source_file") __attribute__((used)) =
    "llc_le_ping.c";

/* The incoming a2 is live on two paths despite the two-argument prototype.
   A naked entry preserves it and forwards the tail callees' return values. */
__attribute__((naked))
uint32_t r_llc_le_ping_proc_err_cb(uint32_t, uint32_t)
{
    __asm__(
        "li    a4, 1\n\t"
        "beq   a1, a4, 2f\n\t"
        "beqz  a1, 1f\n\t"
        "addi  a5, a1, -2\n\t"
        "andi  a5, a5, 255\n\t"
        "bgeu  a4, a5, 4f\n\t"

        "lui   a5, %hi(r_plf_funcs_p)\n\t"
        "lw    a5, %lo(r_plf_funcs_p)(a5)\n\t"
        "lui   a2, %hi(llc_le_ping_err_source_file)\n\t"
        "addi  a2, a2, %lo(llc_le_ping_err_source_file)\n\t"
        "li    a3, 302\n\t"
        "lw    a5, 12(a5)\n\t"
        "jr    a5\n\t"

        "1:\n\t"
        "lbu   a2, 0(a2)\n\t"
        "li    a1, 1\n\t"
        "j     3f\n\t"

        "2:\n\t"
        "lbu   a4, 1(a2)\n\t"
        "li    a5, 18\n\t"
        "bne   a4, a5, 4f\n\t"
        "li    a2, 0\n\t"

        "3:\n\t"
        "lui   a5, %hi(r_ip_funcs_p)\n\t"
        "lw    a5, %lo(r_ip_funcs_p)(a5)\n\t"
        "lw    a5, 1544(a5)\n\t"
        "jr    a5\n\t"

        "4:\n\t"
        "ret\n\t"
    );
}
