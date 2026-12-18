/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 this thunk compiles to a sibling call (`tail`) that forwards the caller's
 * argument registers untouched (the RV32 body below declares them and still compiles to one).
 * Xtensa's windowed ABI has no sibling call: the callee would get stale window registers. So the Xtensa build names every argument and
 * passes it on, as the retail S3 object does (S3 port-glue audit D7). */
#include <stdint.h>

extern uint32_t lmacSetAcParam(uint8_t ac, uint8_t aifs, uint8_t cw_min, uint8_t cw_max, uint16_t txop);

uint32_t ic_set_ac_param(uint8_t ac, uint8_t aifs, uint8_t cw_min, uint8_t cw_max, uint16_t txop)
{
    return lmacSetAcParam(ac, aifs, cw_min, cw_max, txop);
}
#else
#include <stdint.h>

/* Retail tail-calls lmacSetAcParam with a0-a4 untouched, and the callee reads a4 (txop), so the arguments
 * are declared and passed (argfix batch, 2026-12-17); RV32 still compiles this to a bare tail call. */
extern uint32_t lmacSetAcParam(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t ic_set_ac_param(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4)
{
    return lmacSetAcParam(a0, a1, a2, a3, a4);
}
#endif
