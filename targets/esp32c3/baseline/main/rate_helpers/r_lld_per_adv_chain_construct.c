/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void *sdk_cfg_priv_opts;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

#define U8_AT(addr)  (*(volatile uint8_t *)(uintptr_t)(addr))
#define U16_AT(addr) (*(volatile u16_alias *)(uintptr_t)(addr))
#define U32_AT(addr) (*(volatile u32_alias *)(uintptr_t)(addr))

typedef uint32_t (*ip_560_fn)(uint32_t);
typedef uint32_t (*ip_744_fn)(uint32_t, uint32_t, uint32_t,
                              uint32_t, uint32_t, uint32_t,
                              uint16_t *, uint16_t *, uint16_t *);
typedef void (*plf_8_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*plf_188_fn)(uint32_t);

static uint32_t build_packet(uint32_t index, uint32_t descriptor,
                             uint32_t flag, uint16_t args[3])
{
    return ((ip_744_fn)r_ip_funcs_p[744 / 4])(
        index, descriptor, 7, 0, flag, 0, &args[0], &args[1], &args[2]);
}

static uint32_t map_base(uint32_t region)
{
    return ((plf_188_fn)r_plf_funcs_p[188 / 4])(region);
}

uint32_t r_lld_per_adv_chain_construct(uint32_t index)
{
    uintptr_t slot = (uintptr_t)lld_per_adv_env + (index << 2);
    uint32_t env = U32_AT(slot);
    uint32_t group = U8_AT(env + 82u);
    uint32_t descriptor = (uint8_t)(9u * group);
    uint16_t args[3] = { (uint16_t)(0x2000u + 75u * group), 0, 0 };

    uint32_t value = ((ip_560_fn)r_ip_funcs_p[560 / 4])(index);
    args[1] = U16_AT(env + 78u);
    U8_AT(env + 87u) = (uint8_t)value;
    uint32_t flags = U16_AT(env + 72u);
    value = U16_AT(env + 80u);
    U16_AT(env + 74u) = 0;
    U32_AT(env + 68u) = 0;
    args[2] = (uint16_t)value;

    uint32_t added = build_packet(index, descriptor, (flags >> 6) & 1u, args);
    uint32_t total = U32_AT(env + 68u);
    uint32_t bits = (uint32_t)U8_AT(env + 87u) << 10;
    U32_AT(env + 68u) = total + added;

    if (bits & 0x30000u)
        ((plf_8_fn)r_plf_funcs_p[8 / 4])(0, "lld_per_adv.c", 1589);

    uint32_t control_offset = 90u * index;
    uint32_t base = map_base(0x400u);
    value = (U16_AT(base + control_offset + 38u) & 0x3ffu) | bits;
    base = map_base(0x400u);
    U16_AT(base + control_offset + 38u) = (uint16_t)value;

    bits = (uint32_t)U8_AT(env + 85u) << 4;
    if (bits & ~0x30u)
        ((plf_8_fn)r_plf_funcs_p[8 / 4])(0, "lld_per_adv.c", 447);

    base = map_base(0x400u);
    value = (U16_AT(base + control_offset + 4u) & ~0x30u) | bits;
    base = map_base(0x400u);
    U16_AT(base + control_offset + 4u) = (uint16_t)value;

    base = map_base(0x400u);
    U16_AT(base + control_offset + 52u) =
        (uint16_t)(0x1400u + 14u * descriptor);

    uint8_t count = 0;
    for (;;) {
        uint16_t remaining = args[2];
        count = (uint8_t)(count + 1u);
        if (remaining == 0)
            break;

        group = U8_AT(env + 82u);
        flags = U16_AT(env + 72u);
        uint32_t next = (uint8_t)(9u * group + count);
        added = build_packet(index, next, (flags >> 6) & 1u, args);
        total = U32_AT(env + 68u);
        U32_AT(env + 68u) = total + added;

        uint32_t offset = 14u * descriptor;
        base = map_base(0x1400u);
        uint32_t link = U16_AT(base + offset);
        base = map_base(0x1400u);
        U16_AT(base + offset) =
            (uint16_t)((link & 0x8000u) | (0x1400u + 14u * next));
        descriptor = next;
    }

    total = U32_AT(env + 68u);
    uint32_t margin = U16_AT((uintptr_t)&sdk_cfg_priv_opts + 0x32u);
    U8_AT(env + 88u) = count;
    uint32_t duration = (total << 1) + margin;
    uint32_t current_env = U32_AT(slot);
    U32_AT(current_env + 16u) = duration < 626u ? 626u : duration;
    return base;
}
