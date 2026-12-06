/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

static const char tx_ack_test_format[]
    __asm__("tx_ack_test_format") __attribute__((used)) =
    "flag: 0x%x tx_num: %d ack_num: %d rssi: %02d "
    "rssi_max: %02d rssi_min: %02d\n";

/*
 * The original reads bytes at offsets 0 and 4 from the incoming sp,
 * although the supplied prototype has only eight register arguments.
 * The assembly body preserves those reads. A normal eight-argument C
 * call does not establish values for those two bytes.
 */
__attribute__((naked))
uint32_t tx_ack_test(void *arg0, void *arg1, uint32_t arg2, uint32_t arg3,
                     uint32_t arg4, uint32_t arg5, uint32_t arg6, uint32_t arg7)
{
    __asm__ volatile (
        "addi sp, sp, -64\n"
        "sw   s1, 52(sp)\n"
        "mv   s1, a5\n"
        "lui  a5, %hi(PSDU0_OFFSET)\n"
        "sw   s2, 48(sp)\n"
        "lw   s2, %lo(PSDU0_OFFSET)(a5)\n"
        "lui  a5, %hi(tx_pocket_num)\n"
        "sw   s0, 56(sp)\n"
        "sh   zero, %lo(tx_pocket_num)(a5)\n"
        "mv   s0, a3\n"
        "lbu  a5, 68(sp)\n"
        "mv   a3, a4\n"
        "lbu  a4, 64(sp)\n"
        "sw   ra, 60(sp)\n"
        "sw   a6, 12(sp)\n"
        "sw   a7, 8(sp)\n"
        "call tx_ack_init\n"

        "lw   a7, 8(sp)\n"
        "lw   a6, 12(sp)\n"
        "li   a5, 64\n"
        "sb   a5, 0(s2)\n"
        "addi a4, sp, 28\n"
        "mv   a3, a7\n"
        "mv   a2, a6\n"
        "mv   a1, s1\n"
        "mv   a0, s0\n"
        "call tx_ack_start\n"

        "lw   a6, 44(sp)\n"
        "lw   a5, 40(sp)\n"
        "lw   a4, 36(sp)\n"
        "lhu  a3, 32(sp)\n"
        "lw   a1, 28(sp)\n"
        "lui  a0, %hi(tx_ack_test_format)\n"
        "mv   a2, s0\n"
        "addi a0, a0, %lo(tx_ack_test_format)\n"
        "call phy_printf\n"

        "lw   ra, 60(sp)\n"
        "lw   s0, 56(sp)\n"
        "lw   s1, 52(sp)\n"
        "lw   s2, 48(sp)\n"
        "addi sp, sp, 64\n"
        "ret\n"
    );
}
