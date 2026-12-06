/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/debug.h"

extern void wifi_log(int, int, int, const char *, ...);

static inline uint32_t diag_read(uintptr_t address)
{
    return *(volatile uint32_t *)address;
}

void dbg_lmac_diag_statis_dump(void)
{
    wifi_log(6, 0x80000, 3, "");
    wifi_log(6, 0x80000, 3, " DIAG:");
    wifi_log(6, 0x80000, 3, " %-8s %-8s %-8s %-8s %-8s %-8s %-8s",
             "diag0", "diag1", "diag2", "diag3",
             "diag4", "diag5", "diag6");

    const uint32_t d78 = diag_read(WIFI_MAC_DIAG0_REG);
    const uint32_t d7c = diag_read(WIFI_MAC_DIAG1_REG);
    const uint32_t d80 = diag_read(WIFI_MAC_DIAG2_REG);
    const uint32_t d84 = diag_read(WIFI_MAC_DIAG3_REG);
    const uint32_t r314 = diag_read(WIFI_MAC_DIAG4_REG);
    const uint32_t r318 = diag_read(WIFI_MAC_DIAG5_REG);
    const uint32_t r31c = diag_read(WIFI_MAC_DIAG6_REG);

    wifi_log(6, 0x80000, 3, " %-8x %-8x %-8x %-8x %-8x %-8x %-8x",
             (unsigned)d78, (unsigned)d7c, (unsigned)d80, (unsigned)d84,
             (unsigned)r314, (unsigned)r318, (unsigned)r31c);

    wifi_log(6, 0x80000, 3, " %-8s %-8s %-8s %-8s %-8s %-8s",
             "diag7", "diag8", "diag9", "diag10",
             "diag12", "diagsel");

    const uint32_t r320 = diag_read(WIFI_MAC_DIAG7_REG);
    const uint32_t r434 = diag_read(WIFI_MAC_DIAG8_REG);
    const uint32_t r438 = diag_read(WIFI_MAC_DIAG9_REG);
    const uint32_t r43c = diag_read(WIFI_MAC_DIAG10_REG);
    const uint32_t r440 = diag_read(WIFI_MAC_DIAG12_REG);
    const uint32_t d88 = diag_read(WIFI_MAC_DIAGSEL_REG);

    wifi_log(6, 0x80000, 3, " %-8x %-8x %-8x %-8x %-8x %-8x",
             (unsigned)r320, (unsigned)r434, (unsigned)r438,
             (unsigned)r43c, (unsigned)r440, (unsigned)d88);
}
