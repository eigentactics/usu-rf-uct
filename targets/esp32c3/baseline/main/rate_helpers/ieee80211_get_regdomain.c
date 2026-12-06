/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t regdomain_table[];
extern const uint8_t regulatory_data[];

/* Use a C identifier that the compiler will not treat as a builtin. */
extern int regdomain_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

const uint8_t *ieee80211_get_regdomain(const char *country)
{
    const uint8_t *entry = regdomain_table;

    while (entry[0] != 0x23u) {
        if (regdomain_memcmp(country, entry, 2) == 0)
            return regulatory_data + 10u * entry[2];

        entry += 3;
    }

    return NULL;
}
