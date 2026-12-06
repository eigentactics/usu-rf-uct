/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern void esf_buf_recycle(void *);
#ifndef __riscv
uint32_t ic_ebuf_recycle_tx(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
#else /* __riscv */

__attribute__((naked))
uint32_t ic_ebuf_recycle_tx(uint32_t, uint32_t, uint32_t, uint32_t)
#endif /* __riscv */
{
#ifndef __riscv
    (void)a1; (void)a2; (void)a3;
    esf_buf_recycle((void *)(uintptr_t)a0);
    return 0;
#else /* __riscv */
    /* Forward the argument registers and leave the final a0 untouched. */
    __asm__("tail esf_buf_recycle");
#endif /* __riscv */
}
