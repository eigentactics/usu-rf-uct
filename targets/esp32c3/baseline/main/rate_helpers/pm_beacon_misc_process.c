/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef __riscv
/* S3 (Xtensa) port. On RV32 this thunk compiles to a sibling call (`tail`) that forwards the caller's
 * argument registers untouched, which is what the RV32 body below relies on. Xtensa's windowed ABI has no
 * sibling call: the callee would get stale window registers. So the Xtensa build names every argument and
 * passes it on, as the retail S3 object does (S3 port-glue audit S2). */
#include <stdint.h>

extern uint32_t pm_beacon_timestamp_statistic(const uint64_t *timestamp);

uint32_t pm_beacon_misc_process(const uint64_t *timestamp)
{
    return pm_beacon_timestamp_statistic(timestamp);
}
#else
#include <stdint.h>

extern uint32_t pm_beacon_timestamp_statistic(void);

uint32_t pm_beacon_misc_process(void)
{
    return pm_beacon_timestamp_statistic();
}
#endif
