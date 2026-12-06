/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

/* Keep the six-byte copy as an external call to memcpy. */
extern void *copy_peer_address(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint16_t halfword __attribute__((__may_alias__));
typedef uint32_t word __attribute__((__may_alias__));

typedef uint32_t (*address_map_fn)(uint32_t);
typedef uint32_t (*peer_lookup_fn)(const void *, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static inline void *load_slot(void ***table_symbol, unsigned slot)
{
    void **table = *(void **volatile *)table_symbol;
    return ((void *volatile *)table)[slot];
}

static inline uint32_t map_address(uint32_t offset)
{
    return ((address_map_fn)load_slot(&r_plf_funcs_p, 47))(offset);
}

static inline uint16_t load_halfword(uint32_t address)
{
    return *(const volatile halfword *)(uintptr_t)address;
}

static inline void store_halfword(uint32_t address, uint16_t value)
{
    *(volatile halfword *)(uintptr_t)address = value;
}

uint32_t r_lld_adv_start_update_filter_policy_hack(void *activity, void *params)
{
    uint32_t index = (uint32_t)(uintptr_t)activity;
    const volatile uint8_t *p = params;
    const uint8_t *peer = (const uint8_t *)params + 6;
    uint32_t env_slot = (uint32_t)(uintptr_t)lld_adv_env + 4u * index;
    uint32_t env = *(const volatile word *)(uintptr_t)env_slot;

    uint32_t policy_bit;
    uint32_t resolved = 0;
    uint32_t entry_bit5 = 0;
    uint16_t entry_offset = 0;

    if (p[30] & 2u) {
        peer_lookup_fn lookup =
            (peer_lookup_fn)load_slot(&r_ip_funcs_p, 152);
        uint32_t entry = lookup(peer, p[31]);

        if (entry <= 9u) {
            uint32_t stride = 52u * entry;
            uint32_t base = map_address(0x0c60u);

            if (load_halfword(base + stride) & 0x20u) {
                entry_bit5 = 1;
            } else {
                address_map_fn remap =
                    (address_map_fn)load_slot(&r_plf_funcs_p, 47);
                if (!(load_halfword(env + 116u) & 4u))
                    goto unresolved;

                base = remap(0x0c60u);
                if (!(load_halfword(base + stride) & 2u))
                    goto unresolved;
            }

            entry_offset = (uint16_t)(0x0c60u + stride);
            resolved = 1;
            policy_bit = 1;
            goto write_policy;
        }
    }

unresolved:
    policy_bit = 0;
    if (p[39] != 0)
        policy_bit = ((load_halfword(env + 116u) >> 2) ^ 1u) & 1u;

write_policy: {
        uint32_t field32 = p[32];
        uint32_t field39 = p[39];
        uint16_t policy = (uint16_t)((field32 << 8) | (field39 << 6) |
                                    (entry_bit5 << 2) | (resolved << 1) |
                                    policy_bit);
        uint32_t stride = 90u * index;
        uint32_t base = map_address(0x0400u);
        store_halfword(base + stride + 20u, policy);

        if (resolved) {
            base = map_address(0x0400u);
            store_halfword(base + stride + 44u, entry_offset);
        } else {
            uint32_t dest = map_address((uint16_t)(stride + 0x042cu));
            copy_peer_address((void *)(uintptr_t)dest, peer, 6);

            uint16_t peer_type = p[31];
            if (peer_type > 1u) {
                assert_fn report = (assert_fn)load_slot(&r_plf_funcs_p, 2);
                report(0, "lld_adv.c", 1947);
            }

            base = map_address(0x0400u);
            store_halfword(base + stride + 50u, peer_type);
        }

        return base;
    }
}
