/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_rpa_res_list[130];
extern void **r_plf_funcs_p;

extern uint32_t lld_peer_rpa_res(const uint8_t *, uint32_t);
extern uint32_t lld_rpa_res(const uint8_t *, const uint8_t *);

/* Keep the library calls even when the copy or comparison size is constant. */
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef uint8_t *(*em_addr_fn)(uint32_t);

static inline uint8_t *em_addr(uint32_t offset)
{
    return ((em_addr_fn)r_plf_funcs_p[47])(offset);
}

uint32_t lld_priv_rpa_res(uint32_t peer_addr, uint32_t local_addr,
                         uint32_t result_addr)
{
    const uint8_t *peer = (const uint8_t *)(uintptr_t)peer_addr;
    const uint8_t *local = (const uint8_t *)(uintptr_t)local_addr;
    volatile halfword_t *result = (volatile halfword_t *)(uintptr_t)result_addr;

    if (!result_addr || (!peer_addr && !local_addr))
        return 0;
    if (peer && (peer[5] & 0xc0u) != 0x40u)
        return 0;
    if (local && (local[5] & 0xc0u) != 0x40u)
        return 0;

    int peer_seen = !peer;
    int local_seen = !local;

    for (uint32_t i = 0; i < 10; ++i) {
        const uint8_t *entry = lld_rpa_res_list + 13u * i;
        uint8_t valid = entry[0];
        if (!valid)
            continue;

        /* Matches are retained across cache entries, not reset per entry. */
        if (peer && call_memcmp(peer, entry + 1, 6) == 0)
            peer_seen = 1;

        if (local && call_memcmp(local, entry + 7, 6) == 0)
            local_seen = 1;

        if (peer_seen && local_seen) {
            *result = (uint16_t)(0xc60u + 52u * i);
            return valid;
        }
    }

    for (uint32_t i = 0; i < 10; ++i) {
        uint32_t stride = 52u * i;
        const volatile halfword_t *flags =
            (const volatile halfword_t *)(em_addr(0xc60u) + stride);

        if (!(*flags & 0x8000u))
            continue;
        if (peer && !lld_peer_rpa_res(peer, i))
            continue;

        if (local) {
            uint16_t previous = *result;
            flags = (const volatile halfword_t *)(em_addr(0xc60u) + stride);
            if (!(*flags & 0x20u))
                continue;

            const uint8_t *irk = em_addr((uint16_t)(0xc7eu + stride));
            if ((uint16_t)(previous - 0xc60u) <= 520u) {
                const uint8_t *previous_irk =
                    em_addr((uint16_t)(previous + 30u));
                if (call_memcmp(irk, previous_irk, 16) != 0)
                    continue;
            } else if (!lld_rpa_res(irk, local)) {
                continue;
            }
        }

        *result = (uint16_t)(0xc60u + stride);
        uint8_t *entry = lld_rpa_res_list + 13u * i;
        if (peer)
            call_memcpy(entry + 1, peer, 6);
        if (local)
            call_memcpy(entry + 7, local, 6);
        entry[0] = 1;
        return 1;
    }

    return 0;
}
