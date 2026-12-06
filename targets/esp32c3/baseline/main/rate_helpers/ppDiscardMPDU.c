/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/esf_buf.h"

extern void ppEnqueueTxDone(uint32_t);
extern uint32_t pp_post(uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* The tx_status ppDiscardMPDU() reports for a discarded MPDU. */
#define PP_TX_STATUS_DISCARDED 4u

uint32_t ppDiscardMPDU(uint32_t mpdu)
{
    uint32_t desc_addr = *(const volatile alias_u32 *)
        ((uintptr_t)mpdu + offsetof(struct esf_buf, txdesc));
    uintptr_t desc = (uintptr_t)desc_addr;

    /* No tx callbacks for a discarded frame. */
    *(volatile alias_u32 *)(desc + offsetof(struct esf_txdesc, cb_mask)) = 0u;
    *(volatile uint8_t *)(desc + offsetof(struct esf_txdesc, tx_status)) =
        PP_TX_STATUS_DISCARDED;

    ppEnqueueTxDone(mpdu);
    return pp_post(16u, 0u);
}
