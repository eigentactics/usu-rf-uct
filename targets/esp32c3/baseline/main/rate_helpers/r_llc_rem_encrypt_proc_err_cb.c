/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

static const char rem_encrypt_src_file[]
    __asm__("rem_encrypt_src_file") __attribute__((used)) = "llc_encrypt.c";

/* The zero-event path consumes the caller's incoming a2, which is not
   represented in the supplied two-parameter prototype. */
__attribute__((naked))
uint32_t r_llc_rem_encrypt_proc_err_cb(
    uint32_t link_id __attribute__((unused)),
    uint32_t event __attribute__((unused)))
{
    __asm__(
        "lui a4, %hi(llc_env)\n"
        "slli a3, a0, 2\n"
        "addi a4, a4, %lo(llc_env)\n"
        "add a4, a4, a3\n"
        "lw a4, 0(a4)\n"
        "beqz a1, 1f\n"

        "addi a5, a1, -1\n"
        "andi a5, a5, 255\n"
        "li a3, 2\n"
        "bgeu a3, a5, 2f\n"

        "lui a5, %hi(r_plf_funcs_p)\n"
        "lw a5, %lo(r_plf_funcs_p)(a5)\n"
        "lui a2, %hi(rem_encrypt_src_file)\n"
        "addi a2, a2, %lo(rem_encrypt_src_file)\n"
        "li a3, 1558\n"
        "lw a5, 12(a5)\n"
        "jr a5\n"

        "1:\n"
        "lui a5, %hi(r_ip_funcs_p)\n"
        "lw a5, %lo(r_ip_funcs_p)(a5)\n"
        "lbu a2, 0(a2)\n"
        "j 3f\n"

        "2:\n"
        "lbu a5, 68(a4)\n"
        "andi a5, a5, 3\n"
        "beqz a5, 4f\n"
        "lui a5, %hi(r_ip_funcs_p)\n"
        "lw a5, %lo(r_ip_funcs_p)(a5)\n"
        "li a2, 61\n"

        "3:\n"
        "lw a5, 1436(a5)\n"
        "li a1, 19\n"
        "jr a5\n"

        "4:\n"
        "ret\n"
    );
}
