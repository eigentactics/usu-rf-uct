/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *bt_mesh_ext_buf_simple_add(void *buf, size_t len);

typedef uint16_t uar_halfword __attribute__((__may_alias__));

uintptr_t bt_mesh_add_uar_be(void *buf, const void *uar)
{
    const volatile uar_halfword *header = uar;
    const uint8_t *src = uar;
    uint8_t *dst = bt_mesh_ext_buf_simple_add(buf, 2u + (*header & 1u));

    uint16_t word = *header;
    register uintptr_t a0 __asm__("a0") =
        ((uint32_t)(word & 1u) << 15) | ((uint32_t)word >> 1);
    register uint8_t *a1 __asm__("a1") = dst;

    /* Forward the helper's post-call a0 without assuming a C return type. */
    __asm__ volatile (
        "call bt_mesh_ext_put_be16"
        : "+r"(a0), "+r"(a1)
        :
        : "ra", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    uintptr_t result = a0;
    if (*header & 1u)
        dst[2] = src[2];

    return result;
}
