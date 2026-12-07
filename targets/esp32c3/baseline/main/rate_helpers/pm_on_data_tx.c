/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 this thunk compiles to a sibling call (`tail`) that forwards the caller's
 * argument registers untouched, which is what the RV32 body below relies on. Xtensa's windowed ABI has no
 * sibling call: the callee would get stale window registers. So the Xtensa build names every argument and
 * passes it on, as the retail S3 object does (S3 port-glue audit D4). */
#include <stdint.h>

extern uint32_t pm_tx_data_process(uint32_t interface, uint32_t tx);

uint32_t pm_on_data_tx(uint8_t interface, uint8_t tx)
{
    return pm_tx_data_process(interface, tx);
}
#else
#include <stdint.h>

extern uint32_t pm_tx_data_process(void);

uint32_t pm_on_data_tx(void)
{
    return pm_tx_data_process();
}
#endif
