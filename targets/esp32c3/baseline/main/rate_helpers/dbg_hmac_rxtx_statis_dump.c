/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_hmac_cnt[64];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static unsigned cnt8(unsigned offset)
{
    return g_hmac_cnt[offset];
}

static unsigned cnt16(unsigned offset)
{
    return (unsigned)g_hmac_cnt[offset]
         | ((unsigned)g_hmac_cnt[offset + 1] << 8);
}

static unsigned cnt32(unsigned offset)
{
    return (unsigned)g_hmac_cnt[offset]
         | ((unsigned)g_hmac_cnt[offset + 1] << 8)
         | ((unsigned)g_hmac_cnt[offset + 2] << 16)
         | ((unsigned)g_hmac_cnt[offset + 3] << 24);
}

/*
 * Retail layout: one row per interface (sta, ap) of 32/16-bit RX counters,
 * a second RX table of 8/16-bit management counters, then TX counters.
 * g_hmac_cnt offsets match retail; the final format prints seven of the nine
 * values passed, exactly as retail's does.
 */
void dbg_hmac_rxtx_statis_dump(void)
{
    static const char row6[] = " %-3s %-8u %-8u %-6u %-6u %-5u";
    static const char head6[] = " %-3s %-8s %-8s %-6s %-6s %-5s";

    wifi_log(1u, 0x80000u, 3u, "");
    wifi_log(1u, 0x80000u, 3u, " HMAC RX:");
    wifi_log(1u, 0x80000u, 3u, head6, "ifx", "all", "data", "ctl", "mgmt", "bcn/probe");
    wifi_log(1u, 0x80000u, 3u, row6, "sta", cnt32(0), cnt32(4), cnt16(8), cnt16(10), cnt16(12));
    wifi_log(1u, 0x80000u, 3u, row6, "ap", cnt32(20), cnt32(24), cnt16(28), cnt16(30), cnt16(32));

    wifi_log(1u, 0x80000u, 3u, "");
    wifi_log(1u, 0x80000u, 3u, head6, "ifx", "auth", "assoc", "deauth", "action", "amsdu");
    wifi_log(1u, 0x80000u, 3u, row6, "sta", cnt8(15), cnt8(14), cnt8(16), cnt8(17), cnt16(18));
    wifi_log(1u, 0x80000u, 3u, row6, "ap", cnt8(34), cnt8(35), cnt8(36), cnt8(37), cnt16(38));

    wifi_log(1u, 0x80000u, 3u, "");
    wifi_log(1u, 0x80000u, 3u, " HMAC TX:");
    wifi_log(1u, 0x80000u, 3u, " %-8s %-8s %-6s %-6s %-6s %-6s %-7s %-5s %-5s",
             "sta_tx", "ap_tx", "psq_tx", "psq_mc", "psq_uc", "ps_uc1", "reorder", "oos", "amsdu");
    wifi_log(1u, 0x80000u, 3u, " %-8u %-8u %-6u %-6u %-6u %-7u %-5u",
             cnt32(44), cnt32(40), cnt16(48), cnt16(50), cnt16(52),
             cnt16(58), cnt16(54), cnt16(56), cnt16(60));
}
