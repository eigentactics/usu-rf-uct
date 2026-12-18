/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 this thunk compiles to a sibling call (`tail`) that forwards the caller's
 * argument registers untouched, which is what the RV32 body below relies on. Xtensa's windowed ABI has no
 * sibling call: the callee would get stale window registers. So the Xtensa build names every argument and
 * passes it on, as the retail S3 object does (S3 port-glue audit D8). */
#include <stdint.h>

extern uint32_t hal_crypto_mgmt_rx_enabled(uint32_t index);

uint32_t wdev_is_mgmt_hwdecr_enabled(uint8_t index)
{
    return hal_crypto_mgmt_rx_enabled(index);
}
#else
#include <stdint.h>

/* Retail tail-calls hal_crypto_mgmt_rx_enabled with a0 untouched, and the callee reads it, so the
 * arguments are declared and passed (argfix batch, 2026-12-17); it still compiles to a bare tail call. */
extern int hal_crypto_mgmt_rx_enabled(uint32_t);

int wdev_is_mgmt_hwdecr_enabled(uint32_t a0)
{
    return hal_crypto_mgmt_rx_enabled(a0);
}
#endif
