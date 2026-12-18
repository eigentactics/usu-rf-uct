/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 this thunk compiles to a sibling call (`tail`) that forwards the caller's
 * argument registers untouched (the RV32 body below declares them and still compiles to one).
 * Xtensa's windowed ABI has no sibling call: the callee would get stale window registers. So the Xtensa build names every argument and
 * passes it on, as the retail S3 object does (S3 port-glue audit D6). */
#include <stdint.h>

extern uint32_t ppUnregisterTxCallback(uint32_t index);

uint32_t pp_unregister_tx_cb(uint8_t index)
{
    return ppUnregisterTxCallback(index);
}
#else
#include <stdint.h>

/* Retail tail-calls ppUnregisterTxCallback with a0 untouched, and the callee reads it, so the arguments
 * are declared and passed (argfix batch, 2026-12-17); RV32 still compiles this to a bare tail call. */
extern uint32_t ppUnregisterTxCallback(uint32_t);

uint32_t pp_unregister_tx_cb(uint32_t a0)
{
    return ppUnregisterTxCallback(a0);
}
#endif
