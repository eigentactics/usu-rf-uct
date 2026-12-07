/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/mac_regs.h"
#include "pp/pp.h"
#include "pp/trc.h"

extern void *our_wait_eb[12];
extern uint8_t g_mesh_is_started;

/* Use the argument registers observed at these RV32 call sites. */
extern void ppProcessLifeTime(void *, uint32_t, uint32_t *);
extern void hal_mac_tx_config_timeout(uintptr_t, uint32_t, uintptr_t);
extern void hal_mac_tx_set_ppdu(void *, uint8_t *);

typedef uint16_t tx_u16 __attribute__((__may_alias__));
typedef uint32_t tx_u32 __attribute__((__may_alias__));

static inline uint8_t tx_read8(const uint8_t *p, size_t off)
{
    return *(const volatile uint8_t *)(p + off);
}

static inline uint16_t tx_read16(const uint8_t *p, size_t off)
{
    return *(const volatile tx_u16 *)(p + off);
}

static inline uint32_t tx_read32(const uint8_t *p, size_t off)
{
    return *(const volatile tx_u32 *)(p + off);
}

static inline uint8_t *tx_read_ptr(const uint8_t *p, size_t off)
{
    return (uint8_t *)(uintptr_t)tx_read32(p, off);
}

static inline void tx_write8(uint8_t *p, size_t off, uint8_t value)
{
    *(volatile uint8_t *)(p + off) = value;
}

static inline void tx_write16(uint8_t *p, size_t off, uint16_t value)
{
    *(volatile tx_u16 *)(p + off) = value;
}

static inline void tx_write32(uint8_t *p, size_t off, uint32_t value)
{
    *(volatile tx_u32 *)(p + off) = value;
}

/*
 * If mesh is active and the MIB rate adjustment is disabled, the timeout
 * call receives whatever these calls leave in a2.
 */
#ifndef __riscv
/* S3 (Xtensa): each callee with its own prototype, and r0 takes its result as the RV32 chain's a0 does: the
 * TXOP grant and the TXOP frame count are branched on and stored below (S3 port-glue audit D3). */
extern int lmacRequestTxopQueue(uint8_t ac);
extern uint32_t ppCalTxopDur(uint32_t packet, uint32_t limit);
extern void lmacReleaseTxopQueue(uint8_t ac);
#define TX_CALL_CHAIN(symbol, r0, r1, r2) TX_CALL_##symbol(r0, r1, r2)
#define TX_CALL_lmacRequestTxopQueue(r0, r1, r2) ((r0) = (uintptr_t)lmacRequestTxopQueue((uint8_t)(r0)))
#define TX_CALL_ppCalTxopDur(r0, r1, r2) ((r0) = (uintptr_t)ppCalTxopDur((uint32_t)(r0), (uint32_t)(r1)))
#define TX_CALL_lmacReleaseTxopQueue(r0, r1, r2) lmacReleaseTxopQueue((uint8_t)(r0))
#else /* __riscv */
#define TX_CALL_CHAIN(symbol, r0, r1, r2)                                \
    do {                                                               \
        register uintptr_t x0 __asm__("a0") = (r0);                     \
        register uintptr_t x1 __asm__("a1") = (r1);                     \
        register uintptr_t x2 __asm__("a2") = (r2);                     \
        __asm__ volatile ("call " #symbol                              \
                          : "+r"(x0), "+r"(x1), "+r"(x2)                \
                          :                                            \
                          : "ra", "a3", "a4", "a5", "a6", "a7",         \
                            "t0", "t1", "t2", "t3", "t4", "t5", "t6",  \
                            "memory");                                 \
        (r0) = x0;                                                     \
        (r1) = x1;                                                     \
        (r2) = x2;                                                     \
    } while (0)
#endif /* __riscv */

void lmacSetTxFrame(void *arg, uint8_t use_wait)
{
    uint8_t *ac = arg;
    uint8_t *eb = use_wait ? our_wait_eb[0] : tx_read_ptr(ac, offsetof(struct lmac_ac, frame));
    uint8_t *desc = tx_read_ptr(eb, offsetof(struct esf_buf, txdesc));
    uint8_t *buf = tx_read_ptr(eb, offsetof(struct esf_buf, desc));
    uint32_t flags = tx_read32(desc, offsetof(struct esf_txdesc, word0));
    uint8_t *frame = tx_read_ptr(buf, offsetof(struct pp_lldesc, buf));
    uint32_t lifetime;
    uint32_t timeout;

    if (flags & ESF_TXDESC_PREFIXED)
        frame += 8;

    uintptr_t a2 = (uintptr_t)frame;
    unsigned index = PP_TXDESC_QUEUE(tx_read32(desc, offsetof(struct esf_txdesc, word4)));
    uint16_t duration = tx_read16(desc, offsetof(struct esf_txdesc, duration));

    if (flags & LMAC_TXDESC_AMPDU) {
        tx_write16(frame, offsetof(struct net80211_frame, duration), duration);
    } else if (flags & ESF_TXDESC_FRAGMENT) {
        /* Count the frames chained behind this one (free_next links). */
        tx_write8(ac, offsetof(struct lmac_ac, txop_frame_count), 0);
        if (!(flags & ESF_TXDESC_LAST_FRAGMENT)) {
            uint8_t *next = tx_read_ptr(eb, offsetof(struct esf_buf, free_next));
            while (next != NULL) {
                tx_write8(ac, offsetof(struct lmac_ac, txop_frame_count),
                          (uint8_t)(tx_read8(ac, offsetof(struct lmac_ac, txop_frame_count)) + 1u));
                next = tx_read_ptr(next, offsetof(struct esf_buf, free_next));
            }
        }
    } else if (!(tx_read32(ac, offsetof(struct lmac_ac, long_retry)) & 0xff00ff00u)) {
        /* The word at long_retry: bytes 13 and 15 (reserved_13) must be 0. */
        uint8_t *peer;
        if (tx_read16(ac, offsetof(struct lmac_ac, txop_limit)) != 0 &&
            tx_read8(ac, offsetof(struct lmac_ac, txop_frame_count)) == 0 &&
            tx_read8((const uint8_t *)pTxRx,
                     offsetof(struct pp_txrx, txq) + sizeof(struct pp_txq) * index +
                     offsetof(struct pp_txq, blocked)) == 0 &&
            !(flags & ESF_TXDESC_NO_ACK_MASK) &&
            (flags & (LMAC_TXDESC_AMPDU | LMAC_TXDESC_BAR)) != LMAC_TXDESC_AMPDU &&
            (flags & (ESF_TXDESC_PREFIXED | ESF_TXDESC_FRAGMENT | ESF_TXDESC_DATA)) == ESF_TXDESC_DATA &&
            (peer = tx_read_ptr(eb, offsetof(struct esf_buf, trc))) != NULL &&
            tx_read8(peer, offsetof(struct trc, phy_mode)) == TRC_PHY_11G) {
            uintptr_t a0 = (tx_read32(desc, offsetof(struct esf_txdesc, word1)) >> 4) & 15u;
            uintptr_t a1 = 0;

            TX_CALL_CHAIN(lmacRequestTxopQueue, a0, a1, a2);
            if (a0 != 0) {
                a0 = (uintptr_t)eb;
                a1 = tx_read16(ac, 24);
                TX_CALL_CHAIN(ppCalTxopDur, a0, a1, a2);

                uint8_t count = (uint8_t)a0;
                tx_write8(ac, offsetof(struct lmac_ac, txop_frame_count), count);
                desc = tx_read_ptr(eb, offsetof(struct esf_buf, txdesc));
                if (count != 0) {
                    tx_write32(desc, offsetof(struct esf_txdesc, word0),
                               tx_read32(desc, offsetof(struct esf_txdesc, word0)) | LMAC_TXDESC_RTS);
                } else {
                    a0 = (tx_read32(desc, offsetof(struct esf_txdesc, word1)) >> 4) & 15u;
                    TX_CALL_CHAIN(lmacReleaseTxopQueue, a0, a1, a2);
                }
            }
        } else if ((uint8_t)(tx_read8(desc, offsetof(struct esf_txdesc, rate)) - 16u) <= 15u) {
            /* HT rates (16-31, mac_tx_set_htsig()). */
            tx_write16(frame, offsetof(struct net80211_frame, duration), duration);
        }
    }

    uint8_t adjust_rate = tx_read8(&lmacConfMib.plcp_11b_enable, 0);
    desc = tx_read_ptr(eb, offsetof(struct esf_buf, txdesc));
    if (adjust_rate != 0) {
        uint8_t mode = tx_read8(&lmacConfMib.plcp_11b_mode, 0);
        uint8_t rate = tx_read8(desc, offsetof(struct esf_txdesc, rate));

        if (mode != 0) {
            uint8_t adjusted = (uint8_t)(rate - 4u);
            a2 = 3;
            if (adjusted <= 3u)
                tx_write8(desc, offsetof(struct esf_txdesc, rate), adjusted);
        } else {
            a2 = (uint8_t)(rate - 1u);
            if (a2 <= 2u)
                tx_write8(desc, offsetof(struct esf_txdesc, rate), (uint8_t)(rate + 4u));
        }
    }

    uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    if (tx_read8(&g_mesh_is_started, 0) != 0) {
        uint32_t stamp = tx_read32(desc, offsetof(struct esf_txdesc, timestamp));
        uint32_t limit = tx_read32((const uint8_t *)&lmacConfMib.msdu_lifetime[1].lifetime, 0);
        uint32_t remaining = limit - ((now - stamp) >> 10);

        timeout = limit;
        if (remaining <= limit)
            timeout = remaining != 0 ? remaining : 1u;
    } else {
        unsigned mib_off = (tx_read32(desc, offsetof(struct esf_txdesc, word0)) & LMAC_TXDESC_AMPDU)
            ? offsetof(struct lmac_conf_mib, msdu_lifetime[0])
            : offsetof(struct lmac_conf_mib, msdu_lifetime[1]);
        lifetime = tx_read32((const uint8_t *)lmacConfMib.msdu_lifetime, mib_off) << 10;
        ppProcessLifeTime(eb, now, &lifetime);
        a2 = (uintptr_t)&lifetime;

        desc = tx_read_ptr(eb, offsetof(struct esf_buf, txdesc));
        uint32_t remaining = lifetime - now + tx_read32(desc, offsetof(struct esf_txdesc, timestamp));
        timeout = 10;
        if (remaining < lifetime) {
            timeout = remaining >> 10;
            if (timeout == 0)
                timeout = 1;
        }
    }

    hal_mac_tx_config_timeout((uintptr_t)ac, timeout, a2);
    hal_mac_tx_set_ppdu(ac, (uint8_t *)pTxRx);
}

#undef TX_CALL_CHAIN
