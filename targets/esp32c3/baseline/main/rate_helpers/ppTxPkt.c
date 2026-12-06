/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"
#include "pp/pp.h"

extern uint32_t ic_interface_enabled(uint32_t);
extern void esf_buf_recycle(uint32_t);
extern void pp_process_hmac_waiting_txq(uint32_t);
extern void ppTxProtoProc(uint32_t);
extern uint32_t ppProcTxSecFrame(uint32_t);
extern void rcGetSched(uint32_t, uint32_t);
extern void ppCalFrameTimes(uint32_t);
extern uint32_t ppMapTxQueue(uint32_t);
extern uint32_t lmacIsIdle(uint32_t);
extern uint32_t pp_post(uint32_t, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uint32_t interface_index(uint32_t flags)
{
    return PP_TXDESC_IFX(flags);
}

static inline uint32_t access_category(uintptr_t descriptor)
{
    return (load32(descriptor + offsetof(struct esf_txdesc, word1)) >> 4) & 15u;
}

static inline uintptr_t tail_slot(uintptr_t context, uint32_t mapping,
                                  uint32_t flags)
{
    if (mapping == 0u)
        return context + offsetof(struct pp_txrx, txq[0].frames.last) +
               sizeof(struct pp_txq) * PP_TXDESC_QUEUE(flags);

    return context + offsetof(struct pp_txrx, wait_txq[0].last) +
           sizeof(struct pp_ebuf_queue) * interface_index(flags);
}

uint32_t ppTxPkt(uint32_t packet, uint32_t kick)
{
    static const uint8_t expected_ac[8] = {2, 3, 3, 2, 1, 1, 0, 0};
    uintptr_t descriptor =
        load32((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
    uint32_t enabled =
        ic_interface_enabled(interface_index(PP_TXDESC_WORD4(descriptor)));

    descriptor = load32((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
    if (enabled == 0u) {
        wifi_log(6u, 64u, 2u, "lmac if%d stop, discard packet",
                 interface_index(PP_TXDESC_WORD4(descriptor)));
        goto recycle;
    }

    uint32_t classification =
        load32(descriptor + offsetof(struct esf_txdesc, word1));
    uint32_t tid = classification & 15u;
    uint32_t expected = tid < 8u ? expected_ac[tid] : 4u;

    if (((classification >> 4) & 15u) != expected) {
        wifi_log(6u, 2048u, 1u, "%s %u\n", "pp.c", 917);
        for (;;) {
        }
    }

    ppTxProtoProc(packet);
    if (ppProcTxSecFrame(packet) == 1u)
        goto recycle;

    descriptor = load32((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
    uint32_t sched = load32((uintptr_t)packet + PP_EBUF_NODE_OFFSET);
    rcGetSched(sched, (uint32_t)descriptor);
    ppCalFrameTimes(packet);

    uint32_t mapping = ppMapTxQueue(packet);
    if (mapping == 2u) {
        wifi_log(6u, 64u, 2u, "map fail\n");
        goto recycle;
    }
    if (mapping > 1u)
        return 0u;

    descriptor = load32((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
    uint32_t timestamp = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    store32(descriptor + 6u * sizeof(uint32_t), timestamp);

    uintptr_t context = (uintptr_t)*(void *volatile *)&pTxRx;
    uint32_t flags = PP_TXDESC_WORD4(descriptor);
    uint32_t link = packet + offsetof(struct esf_buf, free_next);
    store32(link, 0u);

    uintptr_t slot = tail_slot(context, mapping, flags);
    uintptr_t tail = load32(slot);
    store32(tail, packet);

    flags = PP_TXDESC_WORD4(descriptor);
    store32(tail_slot(context, mapping, flags), link);

    if (mapping == 0u && kick != 0u &&
        lmacIsIdle(access_category(descriptor)) != 0u) {
        descriptor =
            load32((uintptr_t)packet + offsetof(struct esf_buf, txdesc));
        return pp_post(access_category(descriptor), 0u);
    }
    return 0u;

recycle:
    {
        uint8_t type = *(const volatile uint8_t *)(
            (uintptr_t)packet + offsetof(struct esf_buf, type));
        esf_buf_recycle(packet);
        if (type == ESF_BUF_TYPE_TX)
            pp_process_hmac_waiting_txq(1u);  /* retail: a0 = 1 */
        return 1u;
    }
}
