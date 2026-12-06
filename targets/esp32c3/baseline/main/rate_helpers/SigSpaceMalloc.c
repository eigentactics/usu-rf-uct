/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

/* PP_SIG_SPACE_MAX 8-byte signal slots, handed out round-robin. */
extern uint8_t SigInMacISR[PP_SIG_SPACE_MAX * 8];
extern uint16_t CurFreeSigIdx;

void *SigSpaceMalloc(void)
{
    struct pp_txrx *const ctx = pTxRx;
    uint32_t old_count = ctx->sig_space_used;
    uint32_t new_count = old_count + 1u;

    ctx->sig_space_used = new_count;
    if (new_count > PP_SIG_SPACE_MAX) {
        ctx->sig_space_used = old_count;
        return NULL;
    }

    uint16_t index = CurFreeSigIdx;
    uint16_t next = (uint16_t)(index + 1u);
    void *slot = &SigInMacISR[8u * index];

    CurFreeSigIdx = next >= PP_SIG_SPACE_MAX ? 0u : next;
    return slot;
}
