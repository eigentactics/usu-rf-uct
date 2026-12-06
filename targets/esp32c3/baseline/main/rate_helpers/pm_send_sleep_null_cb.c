/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/esf_buf.h"

extern uint32_t pm_tx_null_data_done_process(uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_word_t __attribute__((__may_alias__));

uint32_t pm_send_sleep_null_cb(uint32_t arg)
{
    uint32_t addr = *(const volatile alias_word_t *)(uintptr_t)(arg + offsetof(struct esf_buf, txdesc));
    uint32_t flags = *(const volatile alias_word_t *)(uintptr_t)addr;
    uint32_t value = *(const volatile unsigned char *)(uintptr_t)(addr + offsetof(struct esf_txdesc, tx_status));

    /* TX descriptor word 0 bit 0 is the keep-alive argument. */
    return pm_tx_null_data_done_process(1u, value, flags & 1u);
}
