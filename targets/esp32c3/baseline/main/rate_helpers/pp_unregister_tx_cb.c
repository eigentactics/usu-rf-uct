/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 this thunk compiles to a sibling call (`tail`) that forwards the caller's
 * argument registers untouched, which is what the RV32 body below relies on. Xtensa's windowed ABI has no
 * sibling call: the callee would get stale window registers. So the Xtensa build names every argument and
 * passes it on, as the retail S3 object does (S3 port-glue audit D6). */
#include <stdint.h>

extern uint32_t ppUnregisterTxCallback(uint32_t index);

uint32_t pp_unregister_tx_cb(uint8_t index)
{
    return ppUnregisterTxCallback(index);
}
#else
extern void ppUnregisterTxCallback(void);

void pp_unregister_tx_cb(void)
{
    ppUnregisterTxCallback();
}
#endif
