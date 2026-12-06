/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern void wDev_AppendRxBlocks(void *, void *, void *, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

void wDev_DiscardFrame(void *frame, uint32_t count)
{
    volatile alias_u32 *frame_link =
        (volatile alias_u32 *)((unsigned char *)frame + 8);
    volatile alias_u32 *ctrl_link =
        (volatile alias_u32 *)(void *)&wDevCtrl.rx_head;

    uint32_t next = *frame_link;
    uint32_t previous = *ctrl_link;

    *frame_link = 0;
    *ctrl_link = next;

    wDev_AppendRxBlocks((void *)(uintptr_t)previous, frame,
                        (void *)(uintptr_t)count, next);
}
