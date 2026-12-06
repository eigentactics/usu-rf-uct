/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "core/wifi_menuconfig.h"
#include "pp/lmac.h"

extern void ppProcTxCallback(void *, uint32_t);
extern void ppEnqueueTxDone(void *, uint32_t);
extern void lmac_record_txtime(void *);
extern void rcUpdateTxDone(void *, void *, uint32_t);
extern void pp_post(uint32_t, uint32_t);
extern int lmacIsIdle(uint8_t);
extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void lmacReleaseTxopQueue(uint8_t);
extern void ppProcTxDone(void *);
extern void ppProcessTxQ(uint32_t);

/* TX descriptor word 0: bit 3 asks for a rate-control update unless the
   frame is part of an aggregate; bit 6 marks a frame ppProcTxDone() must
   see. */
#define LMAC_TXDESC_RC_UPDATE      0x00000008u
#define LMAC_TXDESC_RC_UPDATE_MASK (LMAC_TXDESC_AMPDU | LMAC_TXDESC_RC_UPDATE)
#define LMAC_TXDESC_PROC_TXDONE    0x00000040u

/*
 * Preserve the register values at the linked call boundaries:
 * ppEnqueueTxDone gets a1 as left by ppProcTxCallback, and rcUpdateTxDone
 * gets a2 as left by ppEnqueueTxDone or the optional lmac_record_txtime.
 * Ordinary C calls cannot express those register dependencies. The asm
 * tests g_wifi_menuconfig.feature_caps (+64) for WIFI_MENUCONFIG_FTM_RESPONDER.
 */
_Static_assert(offsetof(struct wifi_menuconfig, feature_caps) == 64, "asm offset");
_Static_assert(WIFI_MENUCONFIG_FTM_RESPONDER == 8, "asm mask");
static inline uint32_t notify_tx_done(void *frame)
{
#ifndef __riscv
    ppProcTxCallback(frame, 1);
    ppEnqueueTxDone(frame, 1);
    if ((g_wifi_menuconfig.feature_caps & WIFI_MENUCONFIG_FTM_RESPONDER) != 0)
        lmac_record_txtime(frame);
    return 0;
#else /* __riscv */
    register uint32_t saved_a2 __asm__("a2");

    __asm__ volatile (
        "mv   a0, %[frame]\n\t"
        "li   a1, 1\n\t"
        "call ppProcTxCallback\n\t"
        "mv   a0, %[frame]\n\t"
        "call ppEnqueueTxDone\n\t"
        "lla  a5, g_wifi_menuconfig\n\t"
        "lw   a5, 64(a5)\n\t"
        "andi a5, a5, 8\n\t"
        "beqz a5, 1f\n\t"
        "mv   a0, %[frame]\n\t"
        "call lmac_record_txtime\n\t"
        "1:"
        : "=&r" (saved_a2)
        : [frame] "r" (frame)
        : "ra", "a0", "a1", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return saved_a2;
#endif /* __riscv */
}

void lmacTxDone(void *arg, uint32_t restart)
{
    struct esf_buf *frame = arg;
    const uint8_t ac = (uint8_t)((frame->txdesc->word1 >> 4) & 15u);
    const uint32_t rc_arg = notify_tx_done(frame);
    struct esf_txdesc *desc = frame->txdesc;

    if ((desc->word0 & LMAC_TXDESC_RC_UPDATE_MASK) == LMAC_TXDESC_RC_UPDATE)
        rcUpdateTxDone(frame->trc, desc, rc_arg);

    pp_post(16, 0);

    if (restart != 0u) {
        const struct lmac_ac *instances =
            (const struct lmac_ac *)our_instances_ptr;
        int idle = lmacIsIdle(ac);

        wifi_assert(idle, "lmac.c", "lmacTxDone", 0x9bdu);

        if (instances[ac].txop_queue < LMAC_TXOP_QUEUE_NUM)
            lmacReleaseTxopQueue(ac);

        if ((frame->txdesc->word0 & LMAC_TXDESC_PROC_TXDONE) != 0u)
            ppProcTxDone((void *)(uintptr_t)1);

        ppProcessTxQ(ac);
    }
}
