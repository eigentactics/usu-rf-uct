/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"

extern uint8_t lmac_offchan_in_progress(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void wifi_gpio_debug(uint32_t, uint32_t);
extern void lmacDiscardAgedMSDU(void *, void *, uint8_t);
extern void ppRecycleAmpdu(void *, uint32_t);
extern void pp_post(uint32_t, uint32_t);
extern int lmacIsLongFrame(void *);
extern void lmacSetTxFrame(void *, void *);
extern uint32_t hal_random(void);

/*
 * At these call sites only a0 is prepared. The other argument registers
 * are left over from preceding calls, not initialized to zero. These
 * declarations model that one-argument ABI.
 */
extern void wDev_ftm_set_t1t4(void *);
extern void hal_mac_tx_config_edca(void *);
extern void hal_mac_txq_enable(uint32_t);

_Static_assert(sizeof(void *) == 4, "requires ILP32");

/* Preserve the access widths of the aligned RV32 loads and stores. */
typedef uint32_t lmac_word __attribute__((__may_alias__));
typedef uint16_t lmac_halfword __attribute__((__may_alias__));

static inline uint32_t load_word(const void *p)
{
    return *(const volatile lmac_word *)p;
}

static inline void store_word(void *p, uint32_t value)
{
    *(volatile lmac_word *)p = value;
}

static inline void store_halfword(void *p, uint16_t value)
{
    *(volatile lmac_halfword *)p = value;
}

static inline uint8_t load_byte(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline void store_byte(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline uint8_t *tx_descriptor(const uint8_t *frame)
{
    return (uint8_t *)(uintptr_t)load_word(frame + offsetof(struct esf_buf, txdesc));
}

void lmacTxFrame(void *buffer, uint8_t ac_index)
{
    uint8_t *frame = buffer;
    uint8_t *ac = our_instances_ptr +
                  (size_t)ac_index * sizeof(struct lmac_ac);
    uint32_t flags = load_word(tx_descriptor(frame));

    if ((flags & LMAC_TXDESC_TX_DISCARD) != 0 &&
        lmac_offchan_in_progress() == 0) {
        store_word(ac + offsetof(struct lmac_ac, frame), 0);
        store_byte(ac + offsetof(struct lmac_ac, state), LMAC_AC_STATE_IDLE);
        wifi_log(6, 64, 4, "discard flag");

        flags = load_word(tx_descriptor(frame));
        if ((flags & LMAC_TXDESC_AMPDU) != 0)
            ppRecycleAmpdu(frame, 0);
        else
            lmacDiscardAgedMSDU(ac, frame, 0);

        pp_post(ac_index, 0);
        return;
    }

    uint8_t state = load_byte(ac + offsetof(struct lmac_ac, state));
    wifi_assert(state == LMAC_AC_STATE_IDLE ||
                state == LMAC_AC_STATE_RETRY ||
                state == LMAC_AC_STATE_RETRY_FRAME,
                "lmac.c", "lmacTxFrame", 2230);

    if (load_byte(ac + offsetof(struct lmac_ac, state)) ==
        LMAC_AC_STATE_RETRY_FRAME) {
        wifi_assert(load_word(ac + offsetof(struct lmac_ac, frame)) ==
                        (uintptr_t)frame,
                    "lmac.c", "lmacTxFrame", 2238);
    } else {
        store_word(ac + offsetof(struct lmac_ac, frame),
                   (uint32_t)(uintptr_t)frame);
        wifi_assert(1, "lmac.c", "lmacTxFrame", 2247);

        uint8_t *desc = tx_descriptor(frame);
        flags = load_word(desc);
        /* A reported frame without RTS (and without the no-retry-mark
           bit) gets RTS once it has been retried rts_mpdu_retry times. */
        if ((flags & (ESF_TXDESC_REPORT_DONE | LMAC_TXDESC_RTS |
                      LMAC_TXDESC_NO_RETRY_MARK)) == ESF_TXDESC_REPORT_DONE)
            store_word(desc, flags | LMAC_TXDESC_RTS_ON_RETRY);

        if (lmacIsLongFrame(frame) != 0) {
            flags = load_word(desc);
            if ((flags & LMAC_TXDESC_NO_RETRY_MARK) == 0)
                store_word(desc, (flags & ~LMAC_TXDESC_RTS_ON_RETRY) |
                                 LMAC_TXDESC_RTS);
        }

        flags = load_word(desc);
        if ((flags & LMAC_TXDESC_RTS_ON_RETRY) != 0 &&
            load_byte(ac + offsetof(struct lmac_ac, state)) ==
                LMAC_AC_STATE_RETRY) {
            uint8_t retries = load_byte(desc + offsetof(struct esf_txdesc, rate_attempts));
            if (retries >= load_byte(&lmacConfMib.rts_mpdu_retry)) {
                store_word(desc, (flags & ~LMAC_TXDESC_RTS_ON_RETRY) |
                                 LMAC_TXDESC_RTS);
                /* The short retries so far now count as long retries. */
                uint8_t saved = load_byte(desc + offsetof(struct esf_txdesc, short_retry));
                store_byte(desc + offsetof(struct esf_txdesc, short_retry), 0);
                store_byte(desc + offsetof(struct esf_txdesc, long_retry), saved);
            }
        }

        if ((load_word(desc) & ESF_TXDESC_FTM_TIMESTAMP) != 0)
            wDev_ftm_set_t1t4(frame);

        lmacSetTxFrame(ac, NULL);
    }

    uint32_t bucket = (load_word(tx_descriptor(frame) +
                                 offsetof(struct esf_txdesc, word1)) >> 4) & 15u;
    uint8_t *counter = (uint8_t *)&g_lmac_cnt.tx[bucket].tx_all;
    store_word(counter, load_word(counter) + UINT32_C(1));

    unsigned short_shift =
        2u * load_byte(ac + offsetof(struct lmac_ac, cw_min));
    unsigned limit = load_byte(ac + offsetof(struct lmac_ac, cw_current));
    int use_short_shift = short_shift < limit && lmacIsLongFrame(frame) == 0;
    uint32_t random_value = hal_random();
    unsigned shift = use_short_shift
                         ? 2u * load_byte(ac + offsetof(struct lmac_ac, cw_min))
                         : load_byte(ac + offsetof(struct lmac_ac, cw_current));

    /* RV32 SLL uses only the low five bits of the shift count. */
    uint32_t mask = ~(UINT32_MAX << (shift & 31u));
    store_halfword(ac + offsetof(struct lmac_ac, backoff),
                   (uint16_t)(random_value & mask));
    hal_mac_tx_config_edca(ac);

    store_byte(ac + offsetof(struct lmac_ac, state),
               LMAC_AC_STATE_TRANSMITTING);
    wifi_gpio_debug(9, 2);
    hal_mac_txq_enable(load_byte(ac + offsetof(struct lmac_ac, ac)));
}
