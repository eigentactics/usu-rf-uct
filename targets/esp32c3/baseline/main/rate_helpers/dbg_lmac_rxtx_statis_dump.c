/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/debug.h"
#include "pp/lmac.h"

/* g_lmac_cnt under a local name, keeping this body's byte view. */
extern uint8_t dbg_lmac_cnt[sizeof(struct lmac_cnt)] __asm__("g_lmac_cnt");

#define CNT(field) offsetof(struct lmac_cnt, field)
#define TX(field) offsetof(struct lmac_tx_cnt, field)
extern void wifi_log(int, int, int, const char *, ...);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

void dbg_lmac_rxtx_statis_dump(void)
{
    wifi_log(6, 0x80000, 3, "");
    wifi_log(6, 0x80000, 3, " LMAC TX:");
    wifi_log(6, 0x80000, 3, " %-8s %-3s %-3s %-3s %-3s",
             "tx_all", "lrc", "src", "age", "to");

    for (unsigned int offset = CNT(tx); offset < CNT(tx[LMAC_TX_CNT_NUM]);
         offset += sizeof(struct lmac_tx_cnt)) {
        const uint8_t *p = dbg_lmac_cnt + offset;
        int field4 = p[TX(to)];
        int field3 = p[TX(age)];
        int field2 = p[TX(src)];
        unsigned int count = load_le32(p + TX(tx_all));
        int field1 = p[TX(lrc)];

        wifi_log(6, 0x80000, 3, " %-8u %-3u %-3u %-3u %-3u",
                 count, field1, field2, field3, field4);
    }

    wifi_log(6, 0x80000, 3, "");
    wifi_log(6, 0x80000, 3, " LMAC RX:");
    wifi_log(6, 0x80000, 3, " %-8s %-8s %-8s %-8s %-4s",
             "ampdu", "mdpu", "mgmt", "ctrl", "frag");

    int count4 = (int)dbg_lmac_cnt[CNT(rx_frag)] | ((int)dbg_lmac_cnt[CNT(rx_frag) + 1] << 8);
    unsigned int count3 = load_le32(dbg_lmac_cnt + CNT(rx_ctrl));
    unsigned int count2 = load_le32(dbg_lmac_cnt + CNT(rx_mgmt));
    unsigned int count1 = load_le32(dbg_lmac_cnt + CNT(rx_mpdu));
    unsigned int count0 = load_le32(dbg_lmac_cnt + CNT(rx_ampdu));

    wifi_log(6, 0x80000, 3, " %-8u %-8u %-8u %-8u %-4u",
             count0, count1, count2, count3, count4);

    wifi_log(6, 0x80000, 3, "");
    wifi_log(6, 0x80000, 3, " HW RX:");
    wifi_log(6, 0x80000, 3, " %-8s %-8s %-8s %-8s",
             "rx_suc", "rx_end", "full#1", "full#2");

    unsigned int reg0 = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_STAT_RX_SUC_REG;
    unsigned int reg1 = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_STAT_RX_END_REG;
    unsigned int reg2 = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_STAT_FULL1_REG;
    unsigned int reg3 = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_STAT_FULL2_REG;

    wifi_log(6, 0x80000, 3, " %-8x %-8x %-8x %-8x",
             reg0, reg1, reg2, reg3);
}
