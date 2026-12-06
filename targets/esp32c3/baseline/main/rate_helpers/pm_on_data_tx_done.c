/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* A plain tail call: retail passes its three argument registers straight through
   (arity-crossarchive-01/wifi; the callee's C definition takes all three). */
extern uint32_t pm_tx_data_done_process(uint32_t arg0, uint32_t arg1, uint32_t arg2);

uint32_t pm_on_data_tx_done(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    return pm_tx_data_done_process(arg0, arg1, arg2);
}
