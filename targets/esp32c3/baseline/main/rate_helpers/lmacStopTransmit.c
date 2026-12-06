/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
#include "pp/lmac.h"
#include "pp/pp.h"

extern void hal_mac_tx_set_cca(uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern uint32_t hal_mac_is_txq_valid(uint32_t);
extern void hal_mac_set_txq_invalid(uint32_t);
extern void hal_mac_txq_disable(uint32_t);
extern void ppDirectRecycleAmpdu(void *);
extern void esf_buf_recycle(void *);

#ifdef __riscv
/* Recycle the pending AMPDU of the software queue in TX descriptor
   word 4 (a BAR's queue). */
#endif /* __riscv */
static inline void recycle_queue_ampdu(struct pp_txrx *txrx, uint32_t word4)
{
    struct esf_buf *ampdu = txrx->txq[PP_TXDESC_QUEUE(word4)].ampdu;
#ifdef __riscv

#endif /* __riscv */
    if (ampdu != 0)
        ppDirectRecycleAmpdu(ampdu);
}

#ifndef __riscv
void lmacStopTransmit(uint8_t queue)
{
    uint8_t *instances = (uint8_t *)our_instances_ptr;
    hal_mac_tx_set_cca(3, 0);
    ets_delay_us(16);
    uint32_t was_valid = hal_mac_is_txq_valid(queue);
    hal_mac_set_txq_invalid(queue);
    hal_mac_tx_set_cca(0, 0);
#else /* __riscv */
static void stop_transmit_finish(uint32_t queue, uint8_t *instances,
                                uint32_t was_valid)
    __attribute__((__used__, __noinline__));
#endif /* __riscv */

#ifdef __riscv
static void stop_transmit_finish(uint32_t queue, uint8_t *instances,
                                uint32_t was_valid)
{
#endif /* __riscv */
    struct lmac_ac *ac = (struct lmac_ac *)instances + queue;
    struct esf_buf *eb = ac->frame;
#ifdef __riscv

#endif /* __riscv */
    if (was_valid != 0) {
        hal_mac_txq_disable(queue);
        if (eb == 0)
            return;
#ifdef __riscv

#endif /* __riscv */
        struct esf_txdesc *desc = eb->txdesc;
#ifndef __riscv
        if ((desc->word0 & LMAC_TXDESC_AMPDU) != 0)
#else /* __riscv */
        if ((desc->word0 & LMAC_TXDESC_AMPDU) != 0) {
#endif /* __riscv */
            ppDirectRecycleAmpdu(eb);
#ifndef __riscv
        else if (eb->type == ESF_BUF_TYPE_HDR_ONLY)
#else /* __riscv */
        } else if (eb->type == ESF_BUF_TYPE_HDR_ONLY) {
#endif /* __riscv */
            recycle_queue_ampdu(pTxRx, desc->word4);
#ifndef __riscv
        else
#else /* __riscv */
        } else {
#endif /* __riscv */
            esf_buf_recycle(eb);
#ifdef __riscv
        }

#endif /* __riscv */
        ac->frame = NULL;
        ac->state = LMAC_AC_STATE_IDLE;
    } else if (eb != 0) {
        struct esf_txdesc *desc = eb->txdesc;
        desc->word0 |= LMAC_TXDESC_DISCARD;
#ifdef __riscv

#endif /* __riscv */
        if (eb->type == ESF_BUF_TYPE_HDR_ONLY)
            recycle_queue_ampdu(pTxRx, desc->word4);
    }
}
#ifdef __riscv

void lmacStopTransmit(uint8_t queue);

/*
 * Neither CCA call defines a1 in the original. Leave it untouched on
 * entry to the first call and after set_txq_invalid for the second.
 */
__asm__(
    ".pushsection .text.lmacStopTransmit,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl lmacStopTransmit\n"
    ".type lmacStopTransmit, @function\n"
    "lmacStopTransmit:\n"
    "addi sp, sp, -16\n"
    "sw ra, 12(sp)\n"
    "sw s0, 8(sp)\n"
    "sw s1, 4(sp)\n"
    "sw s2, 0(sp)\n"
    "mv s0, a0\n"
    "la s1, our_instances_ptr\n"
    "lw s1, 0(s1)\n"
    "li a0, 3\n"
    "call hal_mac_tx_set_cca\n"
    "li a0, 16\n"
    "call ets_delay_us\n"
    "mv a0, s0\n"
    "call hal_mac_is_txq_valid\n"
    "mv s2, a0\n"
    "mv a0, s0\n"
    "call hal_mac_set_txq_invalid\n"
    "li a0, 0\n"
    "call hal_mac_tx_set_cca\n"
    "mv a0, s0\n"
    "mv a1, s1\n"
    "mv a2, s2\n"
    "lw s2, 0(sp)\n"
    "lw s1, 4(sp)\n"
    "lw s0, 8(sp)\n"
    "lw ra, 12(sp)\n"
    "addi sp, sp, 16\n"
    "tail stop_transmit_finish\n"
    ".size lmacStopTransmit, .-lmacStopTransmit\n"
    ".popsection\n"
);
#endif /* __riscv */
