/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *esf_buf_alloc(const void *, uint32_t, uint32_t);

uint32_t ic_ebuf_alloc(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    (void)a3;
    return (uint32_t)(uintptr_t)esf_buf_alloc((const void *)(uintptr_t)a0,
                                               a1, a2);
}
