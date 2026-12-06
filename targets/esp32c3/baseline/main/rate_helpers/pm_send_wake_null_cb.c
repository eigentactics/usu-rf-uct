/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/esf_buf.h"

extern uint32_t pm_tx_null_data_done_process(uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t pm_send_wake_null_cb(uint32_t arg)
{
    uintptr_t base = (uintptr_t)arg;
    uintptr_t data = (uintptr_t)*(const volatile alias_u32 *)(base + offsetof(struct esf_buf, txdesc));
    uint32_t flags = *(const volatile alias_u32 *)data;
    uint32_t status = *(const volatile unsigned char *)(data + offsetof(struct esf_txdesc, tx_status));

    /* TX descriptor word 0 bit 0 is the keep-alive argument. */
    return pm_tx_null_data_done_process(0u, status, flags & 1u);
}
