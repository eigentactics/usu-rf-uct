/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

extern void lmacInitAc(uint8_t, uint8_t, uint8_t, uint8_t, uint16_t);
extern void RC_SetBasicRate(void);
extern void rcAttach(void);

static inline void store_le16(uint8_t *dst, uint16_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
}

static inline void store_le32(uint8_t *dst, uint32_t value)
{
    dst[0] = (uint8_t)value;
    dst[1] = (uint8_t)(value >> 8);
    dst[2] = (uint8_t)(value >> 16);
    dst[3] = (uint8_t)(value >> 24);
}

void lmacInit(void)
{
    struct lmac_conf_mib *mib = &lmacConfMib;

    /* Retail stores every field a byte at a time. */
    store_le16((uint8_t *)&mib->reserved_28, 9);
    store_le32((uint8_t *)&mib->msdu_lifetime[0].lifetime, 1536);
    store_le32((uint8_t *)&mib->msdu_lifetime[0].adjust_margin, 1024);
    store_le32((uint8_t *)&mib->msdu_lifetime[1].lifetime, 1024);
    store_le32((uint8_t *)&mib->msdu_lifetime[1].adjust_margin, 512);
    store_le32((uint8_t *)&mib->rx_frag_lifetime, 512);
    /* long_retry_limit 32, short_retry_limit 32, rts_threshold 2346. */
    store_le32((uint8_t *)&mib->long_retry_limit, UINT32_C(0x092a2020));
    store_le16((uint8_t *)&mib->frag_threshold, 256);
    store_le32((uint8_t *)&mib->reserved_36, UINT32_C(0x0fff015f));

    lmacInitAc(2, 3, 4, 10, 0);
    lmacInitAc(3, 7, 4, 10, 0);
    lmacInitAc(1, 2, 3, 4, 3008);
    lmacInitAc(0, 2, 2, 3, 1504);
    lmacInitAc(4, 1, 0, 0, 0);

    /* Preserve the original register arguments without changing the declaration. */
#ifndef __riscv
    ((void (*)(uint32_t, uint32_t))(void *)RC_SetBasicRate)(351, 1);
#else /* __riscv */
    __asm__ volatile (
        "li a0, 351\n\t"
        "li a1, 1\n\t"
        "call RC_SetBasicRate"
        :
        :
        : "ra", "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
#endif /* __riscv */

    rcAttach();
}
