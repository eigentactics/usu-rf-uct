/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"

extern void *our_tx_eb[12];

extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void lmacProcessCollision(uint8_t);
extern void lmacEndFrameExchangeSequence(void *, uint8_t, uint8_t);

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

void lmacProcessTxRtsError(uint32_t error, uint8_t ac, uint32_t defer_end)
{
    if (ac == 10) {
        const unsigned char *eb = our_tx_eb[0];
        const unsigned char *desc =
            (const unsigned char *)(uintptr_t)load_le32(eb + offsetof(struct esf_buf, txdesc));
        /* TX descriptor word 1 bits 7:4: the frame's access category. */
        ac = (uint8_t)((load_le32(desc + offsetof(struct esf_txdesc, word1)) >> 4) & 15u);
    }

    wifi_assert(ac < LMAC_AC_NUM, "lmac.c", "lmacProcessTxRtsError", 1995);

    switch (error) {
    case 1:
    case 3:
    case 4:
    case 5:
        lmacProcessCollision(ac);
        return;

    case 192: {
        struct lmac_ac *instance = (struct lmac_ac *)(our_instances_ptr +
                                   sizeof(struct lmac_ac) * ac);
        instance->state = LMAC_AC_STATE_ERROR;
        if (defer_end == 0)
            lmacEndFrameExchangeSequence(instance, 1, 0);
        return;
    }

    default:
        wifi_log(6, 64, 2, "tx rts error 0x%x\n", error);
        wifi_assert(0, "lmac.c", "lmacProcessTxRtsError", 2032);
        return;
    }
}
