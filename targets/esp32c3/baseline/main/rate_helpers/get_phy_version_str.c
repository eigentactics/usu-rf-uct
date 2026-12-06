/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern char phy_version_str[40];
extern uint32_t phy_get_rf_cal_version(void);

extern int phy_version_sprintf(char *, const char *, ...) __asm__("sprintf");

uint32_t get_phy_version_str(void)
{
    uint32_t version = phy_get_rf_cal_version();

    phy_version_sprintf(phy_version_str, "%d,%s,%s,%s", version, "8bd8c6fc",
                        "Apr 13 2026", "18:46:20");
    return (uint32_t)(uintptr_t)phy_version_str;
}
