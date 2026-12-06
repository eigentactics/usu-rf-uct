/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "pp/hal_mac.h"
#include "pp/lmac.h"

/* `arg` is the access category's struct lmac_ac, read byte-wise with its
   pinned offsets. */
int mac_tx_set_plcp2(void *arg)
{
    const unsigned char *ctx = arg;
    uint8_t index = ctx[offsetof(struct lmac_ac, ac)];
    uintptr_t reg_addr = (uintptr_t)WIFI_MAC_TXQ_PLCP2_REG(0) - (uintptr_t)WIFI_MAC_TXQ_STRIDE * index;
    volatile uint32_t *reg = (volatile uint32_t *)reg_addr;
    uintptr_t tx_addr;
    uintptr_t desc_addr;
    uint32_t flags;

    memcpy(&tx_addr, ctx + offsetof(struct lmac_ac, frame), sizeof tx_addr);
    memcpy(&desc_addr, (const unsigned char *)tx_addr + offsetof(struct esf_buf, txdesc),
           sizeof desc_addr);
    memcpy(&flags, (const unsigned char *)desc_addr + offsetof(struct esf_txdesc, word4),
           sizeof flags);

    uint32_t value = *reg;
    if ((flags & UINT32_C(0xf000)) == UINT32_C(0x1000))
        value |= UINT32_C(0x10);
    else
        value &= ~UINT32_C(0x10);
    *reg = value;

    return 0;
}
