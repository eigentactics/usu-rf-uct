/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/pp.h"

extern void esf_buf_recycle(struct esf_buf *buffer);
extern uint32_t esf_buf_setdown(void);

uint32_t pp_deattach(void)
{
    for (unsigned i = 0; i < 4; ++i) {
        struct esf_buf *const frame = pTxRx->bar_frame[i];

        if (frame != NULL) {
            esf_buf_recycle(frame);
            pTxRx->bar_frame[i] = NULL;
        }
    }

    return esf_buf_setdown();
}
