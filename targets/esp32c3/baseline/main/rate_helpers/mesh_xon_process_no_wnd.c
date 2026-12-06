/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern uint32_t g_mesh_packet_lifetime;
extern void **g_osi_funcs_p;

/*
 * The entry point consumes a timestamp in a1:a2 (low word first)
 * in addition to the declared argument in a0. Keep the entry sequence
 * in assembly so the compiler cannot overwrite those incoming registers.
 */
__attribute__((naked))
uint32_t mesh_xon_process_no_wnd(uint32_t)
{
    __asm__ volatile (
        "addi sp, sp, -32\n"
        "sw ra, 28(sp)\n"
        "sw s0, 24(sp)\n"
        "sw s1, 20(sp)\n"
        "sw s2, 16(sp)\n"
        "sw s3, 12(sp)\n"
        "sw s4, 8(sp)\n"

        "lui a5, %hi(g_mesh_packet_lifetime)\n"
        "lw s1, %lo(g_mesh_packet_lifetime)(a5)\n"
        "lui s4, %hi(g_osi_funcs_p)\n"
        "li a4, -1\n"
        "lw a5, %lo(g_osi_funcs_p)(s4)\n"
        "mv s2, a0\n"
        "bne s1, a4, .Lxon_check_time\n"

        "li a4, 3\n"
        "lw s0, 156(a5)\n"
        "lw a5, 160(a5)\n"
        "ble a0, a4, .Lxon_wait_50\n"
        "li a4, 6\n"
        "ble a0, a4, .Lxon_wait_100\n"
        "li a4, 9\n"
        "ble a0, a4, .Lxon_wait_200\n"
        "j .Lxon_wait_1000\n"

        ".Lxon_check_time:\n"
        "lw a5, 264(a5)\n"
        "mv s3, a2\n"
        "mv s0, a1\n"
        "jalr a5\n"
        "blt a1, s3, .Lxon_wrap\n"
        "bne a1, s3, .Lxon_no_wrap\n"
        "bltu a0, s0, .Lxon_wrap\n"

        ".Lxon_no_wrap:\n"
        "lw a5, %lo(g_osi_funcs_p)(s4)\n"
        "lw a5, 264(a5)\n"
        "jalr a5\n"
        "sub s0, a0, s0\n"
        "sltu a0, a0, s0\n"
        "sub a1, a1, s3\n"
        "sub a1, a1, a0\n"
        "slli a1, a1, 22\n"
        "srli s0, s0, 10\n"
        "or a1, a1, s0\n"
        "j .Lxon_remaining\n"

        ".Lxon_wrap:\n"
        "lw a5, %lo(g_osi_funcs_p)(s4)\n"
        "not s0, s0\n"
        "lw a5, 264(a5)\n"
        "jalr a5\n"
        "add a5, s0, a0\n"
        "add s3, s3, a1\n"
        "addi a4, a5, 1\n"
        "sltu s0, a5, s0\n"
        "sltu a1, a4, a5\n"
        "add s0, s0, s3\n"
        "add a1, a1, s0\n"
        "slli a1, a1, 22\n"
        "srli a4, a4, 10\n"
        "or a1, a1, a4\n"

        ".Lxon_remaining:\n"
        "li a5, 3\n"
        "sub s1, s1, a1\n"
        "blt a5, s2, .Lxon_above_3\n"
        "li a5, 50\n"
        "li a0, 1\n"
        "bge a5, s1, .Lxon_return\n"
        "lw a5, %lo(g_osi_funcs_p)(s4)\n"
        "lw s0, 156(a5)\n"
        "lw a5, 160(a5)\n"
        "j .Lxon_wait_50\n"

        ".Lxon_above_3:\n"
        "li a5, 6\n"
        "blt a5, s2, .Lxon_above_6\n"
        "li a5, 100\n"
        "li a0, 1\n"
        "bge a5, s1, .Lxon_return\n"
        "lw a5, %lo(g_osi_funcs_p)(s4)\n"
        "lw s0, 156(a5)\n"
        "lw a5, 160(a5)\n"
        "j .Lxon_wait_100\n"

        ".Lxon_above_6:\n"
        "li a5, 9\n"
        "blt a5, s2, .Lxon_above_9\n"
        "li a5, 200\n"
        "li a0, 1\n"
        "bge a5, s1, .Lxon_return\n"
        "lw a5, %lo(g_osi_funcs_p)(s4)\n"
        "lw s0, 156(a5)\n"
        "lw a5, 160(a5)\n"
        "j .Lxon_wait_200\n"

        ".Lxon_above_9:\n"
        "li a5, 1000\n"
        "li a0, 1\n"
        "bge a5, s1, .Lxon_return\n"
        "lw a5, %lo(g_osi_funcs_p)(s4)\n"
        "lw s0, 156(a5)\n"
        "lw a5, 160(a5)\n"

        ".Lxon_wait_1000:\n"
        "li a0, 1000\n"
        "j .Lxon_wait\n"
        ".Lxon_wait_200:\n"
        "li a0, 200\n"
        "j .Lxon_wait\n"
        ".Lxon_wait_100:\n"
        "li a0, 100\n"
        "j .Lxon_wait\n"
        ".Lxon_wait_50:\n"
        "li a0, 50\n"
        ".Lxon_wait:\n"
        "jalr a5\n"
        "jalr s0\n"
        "li a0, 0\n"

        ".Lxon_return:\n"
        "lw ra, 28(sp)\n"
        "lw s0, 24(sp)\n"
        "lw s1, 20(sp)\n"
        "lw s2, 16(sp)\n"
        "lw s3, 12(sp)\n"
        "lw s4, 8(sp)\n"
        "addi sp, sp, 32\n"
        "ret\n"
    );
}
