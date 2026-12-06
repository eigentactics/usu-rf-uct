/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* The original tail call forwards whatever wifi_log leaves in RV32 a0.
   This ABI alias lets the caller capture that register. */
extern uint32_t wifi_log_result(unsigned, unsigned, unsigned,
                                const char *, ...) __asm__("wifi_log");

uint32_t pm_illegal_beacon_logger(void)
{
    wifi_log(6u, 0x1000u, 3u, "The router/mobile-hotspot does not follow Wi-Fi protocol.");
    wifi_log(6u, 0x1000u, 3u, "Please report this bug to the manufaturer of the router/mobile-hotspot.");
    return wifi_log_result(6u, 0x1000u, 3u, "And use another outer/mobile-hotspot instead.");
}
