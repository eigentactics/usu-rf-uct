/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint8_t MESH_ZERO_ADDR[6];
extern int esp_mesh_match_self(const uint8_t *addr);

/* Keep this as a call to memcmp rather than a compiler builtin. */
extern int mesh_votes_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static inline uint32_t mesh_votes_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_compute_my_votes(void *arg)
{
    const uint8_t *list = arg;
    const uint8_t enabled = list[4];
    const uint8_t *node =
        (const uint8_t *)(uintptr_t)mesh_votes_load_le32(list);
    uint32_t self_votes = 0;
    uint32_t zero_addr_votes = 0;

    if (enabled == 0)
        return 0;

    do {
        const uint8_t *info =
            (const uint8_t *)(uintptr_t)mesh_votes_load_le32(node + 92);

        if (info != NULL) {
            unsigned type = g_mesh_topology == 0
                ? (unsigned)info[15]
                : (unsigned)node[102] | ((unsigned)node[103] << 8);

            if (type == 2) {
                const uint8_t *addr = info + 31;

                if (esp_mesh_match_self(addr) != 0 && info[37] != 0x88)
                    ++self_votes;
                else if (mesh_votes_memcmp(addr, MESH_ZERO_ADDR, 6) == 0)
                    ++zero_addr_votes;
            }
        }

        node = (const uint8_t *)(uintptr_t)mesh_votes_load_le32(node + 112);
    } while (node != NULL);

    return self_votes != 0 ? self_votes + zero_addr_votes : 0;
}
