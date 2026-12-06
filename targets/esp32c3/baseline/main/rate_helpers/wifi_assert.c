/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);

void wifi_assert(int condition, const char *first, const char *second,
                 uint32_t line)
{
    if (condition != 0)
        return;

    wifi_log(4, 1, 1, "%s %s %u\n",
             first, second, (unsigned long)line);

    for (;;) {
    }
}
