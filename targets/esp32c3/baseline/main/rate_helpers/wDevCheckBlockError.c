/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/esf_buf.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_assert(int, const char *, const char *, uint32_t);

/* TX descriptor word 0 bit 4: check the frame's data blocks for overruns. */
#define WDEV_TXDESC_CHECK_BLOCKS 0x00000010u
/* The guard word after each block's data, and the one block size that
   carries none. */
#define WDEV_BLOCK_GUARD      UINT32_C(0xdeadbeef)
#define WDEV_BLOCK_SIZE_NOGUARD 0xffcu

void wDevCheckBlockError(void *arg)
{
    /* Retail reloads every field; the volatile views keep those loads. */
    const volatile struct esf_buf *eb = arg;
    const volatile struct esf_txdesc *txdesc = eb->txdesc;

    if ((txdesc->word0 & WDEV_TXDESC_CHECK_BLOCKS) == 0)
        return;

    const volatile struct pp_lldesc *block = eb->desc;

    while (block != 0) {
        const uint32_t control = block->ctrl;
        const uintptr_t buffer = (uintptr_t)block->buf;
        const uintptr_t trailer = buffer + (control & PP_LLDESC_SIZE_MASK);
        const uint32_t marker = *(const volatile uint32_t *)trailer;

        if (marker != WDEV_BLOCK_GUARD &&
            (block->ctrl & PP_LLDESC_SIZE_MASK) != WDEV_BLOCK_SIZE_NOGUARD) {
            const uint32_t first_word = *(const volatile uint32_t *)buffer;
            wifi_log(6u, 32u, 1u, "dirty buf %08x: %08x, %08x: %08x\n", buffer, first_word, trailer, marker);
            wifi_assert(0, "wdev.c", "wDevProcessDirtyBuf", 3510u);
        }

        if ((uintptr_t)eb->desc_last == (uintptr_t)block)
            return;

        block = block->next;
    }
}
