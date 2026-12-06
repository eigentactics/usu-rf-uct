/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*prepare_fn)(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint16_t *, uint16_t *, uint16_t *);

typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uintptr_t (*map_fn)(uint32_t);
typedef uint32_t (*duration_fn)(uint32_t, uint32_t);

static inline uint8_t load8(uintptr_t addr)
{
    return *(volatile const uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(volatile const alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(volatile const alias_u32 *)addr;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static inline void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static inline uintptr_t map_region(uint32_t offset)
{
    return ((map_fn)r_plf_funcs_p[188 / 4])(offset);
}

static inline void report_assertion(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", line);
}

uint32_t r_lld_adv_ext_chain_connectable_construct(uint32_t adv_id)
{
    const uintptr_t env = load32((uintptr_t)lld_adv_env + (adv_id << 2));
    const uintptr_t duration_addr = env + 108u;
    const uint32_t slot = load8(env + 135u);
    const uint32_t first_desc = (uint8_t)(9u * slot);
    const uint32_t second_desc = (uint8_t)(first_desc + 1u);
    uint16_t data_offset = (uint16_t)(0x2000u + 75u * slot);
    uint16_t data_length = 0;
    uint16_t remaining = 0;

    uint32_t props = load16(env + 116u);
    const uint32_t mode = props & 3u;
    const uint32_t first_flag =
        (props & 0x40u) != 0u && load8(env + 142u) == 0u;

    uint32_t result = ((prepare_fn)r_ip_funcs_p[432 / 4])(
        adv_id, first_desc, 7, mode, 0, 0, 1, 1, 0, first_flag,
        &data_offset, &data_length, &remaining);

    uint32_t duration = load32(duration_addr);
    props = load16(env + 116u);
    void **ip = r_ip_funcs_p;
    store32(duration_addr, duration + result);
    data_length = load16(env + 126u);
    remaining = load16(env + 130u);

    result = ((prepare_fn)ip[432 / 4])(
        adv_id, second_desc, 7, mode, 1, (props >> 2) & 1u, 1, 0,
        0, (props >> 6) & 1u, &data_offset, &data_length, &remaining);
    store32(duration_addr, load32(duration_addr) + result);

    if (remaining != 0u)
        report_assertion(1633);

    const uint32_t shifted = (uint32_t)load8(env + 145u) << 10;
    if ((shifted & 0x30000u) != 0u)
        report_assertion(1589);

    const uint32_t control_offset = 90u * adv_id;
    uintptr_t base = map_region(0x400u);
    uint16_t word = load16(base + (control_offset + 38u));
    base = map_region(0x400u);
    store16(base + (control_offset + 38u),
            (uint16_t)((word & 0x03ffu) | shifted));

    base = map_region(0x400u);
    word = load16(base + (control_offset + 4u));
    base = map_region(0x400u);
    store16(base + (control_offset + 4u),
            (uint16_t)((word & 0xffcfu) | 0x0010u));

    const uint32_t second_offset = 14u * second_desc;
    base = map_region(0x400u);
    store16(base + (control_offset + 52u),
            (uint16_t)(0x1400u + second_offset));

    uint32_t rate = load8(env + 144u);
    if (rate == 3u)
        rate = 2u;
    result = ((duration_fn)r_modules_funcs_p[4 / 4])(34, rate);

    duration = load32(duration_addr);
    const uint32_t third_slot = load8(env + 135u);
    store32(duration_addr, duration + result + 150u);
    const uint32_t third_desc = (uint8_t)(9u * third_slot + 2u);

    base = map_region(0x1400u);
    word = load16(base + second_offset);
    base = map_region(0x1400u);
    store16(base + second_offset,
            (uint16_t)((word & 0x8000u) | (0x1400u + 14u * third_desc)));

    result = ((prepare_fn)r_ip_funcs_p[432 / 4])(
        adv_id, third_desc, 8, 0, 1, 1, 0, 0, 0, 0,
        &data_offset, &data_length, &remaining);
    *(volatile uint8_t *)(env + 146u) = 3u;
    return result;
}
