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
extern int hal_crypto_mgmt_rx_enabled(void);

int wdev_is_mgmt_hwdecr_enabled(void)
{
    return hal_crypto_mgmt_rx_enabled();
}
#endif
