/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 this thunk compiles to a sibling call (`tail`) that forwards the caller's
 * argument registers untouched, which is what the RV32 body below relies on. Xtensa's windowed ABI has no
 * sibling call: the callee would get stale window registers. So the Xtensa build names every argument and
 * passes it on, as the retail S3 object does (S3 port-glue audit D5). */
#include <stdint.h>

extern uint32_t ppRegisterTxCallback(uint32_t callback, uint32_t index, uint32_t selector);

uint32_t pp_register_tx_cb(uint32_t callback, uint8_t index, uint8_t selector)
{
    return ppRegisterTxCallback(callback, index, selector);
}
#else
extern void ppRegisterTxCallback(void);

void pp_register_tx_cb(void)
{
    ppRegisterTxCallback();
}
#endif
