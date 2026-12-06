/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

int wapi_set_key(uint8_t *, uint32_t, uint8_t *, uint8_t *);

/*
 * The retail entry point forwards incoming a4-a7 to ppInstallKey and
 * replaces the stack word at entry sp. Define the body in assembly so
 * those ABI effects are preserved despite the four-parameter prototype.
 */
__asm__(
    ".pushsection .rodata.wapi_set_key,\"a\",@progbits\n"
    ".p2align 2\n"
    ".Lwapi_set_key_broadcast:\n"
    ".byte 255,255,255,255,255,255,0\n"
    ".popsection\n"

    ".pushsection .text.wapi_set_key,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl wapi_set_key\n"
    ".type wapi_set_key,@function\n"
    "wapi_set_key:\n"
    "addi sp, sp, -64\n"
    "sw ra, 60(sp)\n"
    "sw a0, 44(sp)\n"
    "sw a1, 40(sp)\n"
    "sw a2, 36(sp)\n"
    "sw a3, 32(sp)\n"
    "sw a4, 28(sp)\n"
    "sw a5, 24(sp)\n"
    "sw a6, 20(sp)\n"
    "sw a7, 16(sp)\n"
    /* Retail +0x4: a7 for ppInstallKey is the incoming stack word (argument 9), read before
       the word is overwritten with the key-index byte below. */
    "lw t0, 64(sp)\n"
    "sw t0, 12(sp)\n"

    "mv a0, a2\n"
    "lui a1, %hi(.Lwapi_set_key_broadcast)\n"
    "addi a1, a1, %lo(.Lwapi_set_key_broadcast)\n"
    "li a2, 6\n"
    "call memcmp\n"

    "li t1, 4\n"
    "bnez a0, .Lwapi_set_key_store\n"
    "lw t1, 32(sp)\n"
    ".Lwapi_set_key_store:\n"
    "lw t0, 44(sp)\n"
    "sb t1, 388(t0)\n"
    "andi t1, t1, 255\n"
    "sw t1, 64(sp)\n"

    "lw a0, 40(sp)\n"
    "lw a1, 36(sp)\n"
    "lw a2, 32(sp)\n"
    "lw a3, 28(sp)\n"
    "lw a4, 24(sp)\n"
    "lw a5, 20(sp)\n"
    "lw a6, 16(sp)\n"
    "lw a7, 12(sp)\n"
    "lw ra, 60(sp)\n"
    "addi sp, sp, 64\n"
    "tail ppInstallKey\n"
    ".size wapi_set_key, .-wapi_set_key\n"
    ".popsection\n"
);
