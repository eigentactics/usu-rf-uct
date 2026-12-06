/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_fill_FHS_buf(uint32_t, uint32_t, uint32_t, uint32_t,
                              uint32_t, uint32_t, uint32_t, uint32_t);

typedef uint32_t __attribute__((__may_alias__)) fhs_word_t;

static uint32_t __attribute__((__used__, __noinline__))
rw_bt_v9_fill_FHS_buf_body(uint32_t dst_addr,
                          const volatile fhs_word_t *entry_sp,
                          uint32_t a2, uint32_t a3, uint32_t a4,
                          uint32_t a5, uint32_t a6, uint32_t a7)
{
    volatile fhs_word_t *dst = (volatile fhs_word_t *)(uintptr_t)dst_addr;
    uint32_t stack0 = entry_sp[0];
    uint32_t stack1 = entry_sp[1];

    dst[1] = UINT32_C(0x80000000)
           | (a2 & UINT32_C(0x3))
           | ((a3 & UINT32_C(0x00ffffff)) << 2)
           | ((a4 & UINT32_C(0x1)) << 26)
           | ((a5 & UINT32_C(0x3)) << 28);
    dst[2] = (a6 & UINT32_C(0xff))
           | ((a7 & UINT32_C(0xffff)) << 8)
           | (stack0 << 24);
    dst[3] = ((stack0 >> 8) & UINT32_C(0xffff))
           | ((stack1 & UINT32_C(0x7)) << 16);

    return dst_addr;
}

/*
 * The binary consumes two words at the entry stack pointer in addition
 * to the eight register arguments. Store a1 before reading those words,
 * then reuse a1 to pass the unmodified entry stack pointer to the C body.
 */
__asm__(
    ".pushsection .text.rw_bt_v9_fill_FHS_buf,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl rw_bt_v9_fill_FHS_buf\n"
    ".type rw_bt_v9_fill_FHS_buf,@function\n"
    "rw_bt_v9_fill_FHS_buf:\n"
    "    sw a1, 0(a0)\n"
    "    mv a1, sp\n"
    "    tail rw_bt_v9_fill_FHS_buf_body\n"
    ".size rw_bt_v9_fill_FHS_buf, .-rw_bt_v9_fill_FHS_buf\n"
    ".popsection\n"
);
