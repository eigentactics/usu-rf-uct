/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/hal_mac.h"
#include "pp/lmac.h"

extern void hal_mac_fill_hwtxop(void *, uint32_t, uint32_t);

/* The descriptor layout uses aligned 32-bit words, including pointers. */
typedef uint32_t descriptor_word __attribute__((__may_alias__));

static uint32_t load_descriptor_word(const volatile uint8_t *p)
{
    return *(const volatile descriptor_word *)p;
}

#define AC(field) offsetof(struct lmac_ac, field)

/* Program the access category's TXOP: `arg` is its struct lmac_ac, read
   through a volatile byte view with the pinned offsets; `eb` is its frame
   and `txdesc` that frame's TX descriptor. */
int mac_tx_set_txop_q(void *arg)
{
    const volatile uint8_t *q = arg;
    uint32_t queue = q[AC(ac)];
    const volatile uint8_t *eb =
        (const volatile uint8_t *)(uintptr_t)load_descriptor_word(q + AC(frame));
    uint32_t mode = q[AC(txop_queue)];
    const volatile uint8_t *txdesc =
        (const volatile uint8_t *)(uintptr_t)load_descriptor_word(eb + offsetof(struct esf_buf, txdesc));
    volatile uint32_t *txop_reg =
        (volatile uint32_t *)(uintptr_t)(WIFI_MAC_TXQ_PLCP2_REG(0) - WIFI_MAC_TXQ_STRIDE * queue);

    if (mode > 2u) {   /* LMAC_TXOP_QUEUE_NONE */
        *txop_reg = *txop_reg & 0xf0ffffffu;
        return 0;
    }

    uint32_t limit = q[AC(txop_frame_count)];
    *txop_reg = (*txop_reg & 0xf0ffffffu) | ((limit & 0x0fu) << 24);
    *txop_reg = (*txop_reg & 0xcfffffffu) | (mode << 28);

    volatile uint32_t *queue_reg = &WIFI_MAC_REG32(WIFI_MAC_TXQ_PLCP0_REG(queue));

    if ((load_descriptor_word(txdesc) & LMAC_TXDESC_RTS) == 0u)
        *queue_reg = *queue_reg & 0xf7ffffffu;

    uint32_t set_bit = (load_descriptor_word(txdesc) & ESF_TXDESC_FRAGMENT_MASK) == ESF_TXDESC_FRAGMENT;
    uint32_t value = *queue_reg;
    if (set_bit)
        value |= 0x00400000u;
    else
        value &= 0xffbfffffu;

    /* The frames chained behind it (ppCalTxopDur(), free_next links). */
    void *node = (void *)(uintptr_t)load_descriptor_word(eb + offsetof(struct esf_buf, free_next));
    *queue_reg = value;

    uint8_t index = 1;
    while (node != 0) {
        hal_mac_fill_hwtxop(node, q[AC(txop_queue)], index);
        if (index == limit)
            break;

        index = (uint8_t)(index + 1u);
        node = (void *)(uintptr_t)
            load_descriptor_word((const volatile uint8_t *)node + offsetof(struct esf_buf, free_next));
    }

    return 0;
}
