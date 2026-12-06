/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_rcandidate[10];
extern uint32_t esp_mesh_match_self(const void *);

/* Keep these as external calls rather than compiler builtins. */
extern void *candidate_copy(void *, const void *, size_t) __asm__("memcpy");
extern int candidate_compare(const void *, const void *, size_t) __asm__("memcmp");

uint32_t mesh_set_root_candidate(void *addr, void *rssi,
                                 uint32_t score, uint32_t field)
{
    volatile uint8_t *candidate = s_mesh_rcandidate;

    if (addr == NULL) {
        for (unsigned i = 4; i < 8; ++i)
            candidate[i] = 0;
        for (unsigned i = 0; i < 4; ++i)
            candidate[i] = 0;
        candidate[8] = 0;
        candidate[9] = 0;
        candidate[6] = 0x88;
        return 0;
    }

    candidate[6] = (uint8_t)(uintptr_t)rssi;
    candidate[8] = (uint8_t)field;
    candidate[9] = (uint8_t)(field >> 8);

    if (esp_mesh_match_self(addr) != 0) {
        candidate[7] = 0x80;
        candidate_copy(s_mesh_rcandidate, addr, 6);
    } else if (candidate_compare(s_mesh_rcandidate, addr, 6) == 0) {
        uint32_t old_score = candidate[7];
        candidate[7] = (uint8_t)(old_score >= score ? old_score : score);
    } else {
        candidate_copy(s_mesh_rcandidate, addr, 6);
        candidate[7] = (uint8_t)score;
    }

    return 0;
}
