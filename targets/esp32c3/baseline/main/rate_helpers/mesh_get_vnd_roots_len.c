/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern int is_my_ie_encrypted(void);
extern const char *roots_type2str(uint8_t type);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

uint32_t mesh_get_vnd_roots_len(void)
{
    const int encrypted = is_my_ie_encrypted();
    uint32_t total = 0;

    for (uint8_t type = 0; type < 4; ++type) {
        const uint8_t *entry = &wifi_vnd_ext_mesh_roots[8u * type];

        /* Bit 0 of the little-endian flags word is in its first byte. */
        if ((entry[0] & 1u) == 0u)
            continue;

        const int count = entry[1];
        const int payload_len = 12 * count;
        const int plain_len = payload_len + 13;
        const uint32_t len = encrypted
            ? (((uint32_t)payload_len + 21u) & ~15u) + 7u
            : (uint32_t)plain_len;

        if (plain_len > 247) {
            const char *name = roots_type2str(type);
            wifi_log(1u, 0x200000u, 1u,
                     "%d<error>%s count:%d, roots IE oversize:%d, max:%d\n",
                     1964, name, count, plain_len, 247);
        }

        total += len;
    }

    return total;
}
