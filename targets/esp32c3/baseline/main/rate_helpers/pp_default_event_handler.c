/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint32_t pp_default_event_handler(void)
{
    wifi_log(6u, 2048u, 1u, "%s %u\n", "pp.c", 376);
    for (;;) {
    }
}
