/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int mesh_ap_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_ap_list_find_expire(uint32_t list_addr,
                                     uint32_t candidate_addr)
{
    if (candidate_addr == 0 || list_addr == 0)
        return 0;

    const unsigned char *candidate =
        (const unsigned char *)(uintptr_t)candidate_addr;
    uint32_t entry_addr =
        load_le32((const unsigned char *)(uintptr_t)list_addr);

    while (entry_addr != 0) {
        const unsigned char *entry =
            (const unsigned char *)(uintptr_t)entry_addr;

        if (entry[108] == 0 && mesh_ap_memcmp(entry, candidate, 6) == 0) {
            const unsigned char *entry_info =
                (const unsigned char *)(uintptr_t)load_le32(entry + 92);
            const unsigned char *candidate_info =
                (const unsigned char *)(uintptr_t)load_le32(candidate + 92);

            if (candidate_info[45] < entry_info[45])
                return 1;
        }

        entry_addr = load_le32(entry + 112);
    }

    return 0;
}
