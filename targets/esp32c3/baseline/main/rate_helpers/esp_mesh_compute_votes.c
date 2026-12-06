/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_ext_vote_state[28];
extern int esp_mesh_match_self(const void *);

/* Keep these as external calls even when compiling with builtins enabled. */
extern int vote_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *vote_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t vote_counter_t __attribute__((__may_alias__));

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_compute_votes(void *unused, void *mesh_ie,
                                void *self_votes, void *total_votes)
{
    const uint8_t *ie = mesh_ie;
    _Alignas(4) uint8_t candidate[6] = {0};

    (void)unused;

    if (ie[7] == 0) {
        if (vote_memcmp(ie + 31, MESH_ZERO_ADDR, 6) != 0 &&
            ie[37] != 0x88) {
            vote_memcpy(candidate, ie + 31, 6);
        }
    } else if ((ie[30] & 2u) != 0 &&
               vote_memcmp(ie + 38, MESH_ZERO_ADDR, 6) != 0 &&
               ie[44] != 0x88) {
        uint8_t local_type = g_mesh_ie[7];
        uint32_t candidate_state = ie[50];

        if (local_type == 0) {
            if (candidate_state == 1)
                return UINT32_MAX;
        } else if (load_le32(g_mesh_ext_vote_state + 20) != candidate_state) {
            return UINT32_MAX;
        }

        vote_memcpy(candidate, ie + 38, 6);
    }

    if (vote_memcmp(candidate, MESH_ZERO_ADDR, 6) == 0)
        return 0;

    if (total_votes != NULL) {
        vote_counter_t *count = total_votes;
        *count = (uint16_t)(*count + 1u);
    }

    if (self_votes != NULL && esp_mesh_match_self(candidate) != 0) {
        vote_counter_t *count = self_votes;
        *count = (uint16_t)(*count + 1u);
    }

    return 0;
}
