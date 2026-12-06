/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern void *sync_info_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*assert_fn)(const char *, const char *, int);
typedef void (*sync_data_fn)(uint8_t, uint32_t *, uint16_t *, uint8_t *);
typedef volatile uint8_t *(*em_map_fn)(uint16_t);

static uint8_t load_u8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static uint16_t load_u16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static uint32_t load_u32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static void adv_assert(int line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(NULL, "lld_adv.c", line);
}

static volatile uint8_t *em_map(uint16_t addr)
{
    return ((em_map_fn)r_plf_funcs_p[188 / 4])(addr);
}

static int32_t sync_offset(uint32_t clock, uint32_t reference,
                           int32_t correction)
{
    uint32_t delta = (clock - reference) & 0x0fffffffu;

    if (delta > 0x08000000u)
        delta = 0u - ((reference - clock) & 0x0fffffffu);

    /* RV32 MUL keeps the low 32 bits; SRAI then shifts them as signed. */
    return ((int32_t)(delta * 625u) >> 1) + correction;
}

uint32_t r_lld_adv_sync_info_set(uint32_t index)
{
    struct {
        uint16_t reserved;
        uint16_t event_counter;
        uint32_t clock;
        uint8_t channel_map[5];
    } sync;

    uintptr_t env = load_u32((uintptr_t)lld_adv_env + (index << 2));
    uintptr_t timing = env + (load_u8(env + 149) ? 52u : 0u);

    if ((load_u16(env + 116) & 19u) ||
        !load_u32(env + 104) ||
        load_u8(env + 148))
        adv_assert(1243);

    sync_data_fn get_sync_data = (sync_data_fn)r_ip_funcs_p[784 / 4];
    get_sync_data(load_u8(env + 136), &sync.clock, &sync.event_counter,
                  sync.channel_map);

    uint32_t clock = sync.clock;
    uint32_t reference = load_u32(timing + 4);
    int32_t correction = -30 * (int32_t)load_u16(env + 122);
    int32_t min_offset = (int32_t)(load_u32(env + 112) + 300u);
    uint16_t counter = sync.event_counter;
    int32_t offset = sync_offset(clock, reference, correction);

    if (offset <= min_offset) {
        do {
            clock = (clock + (load_u32(env + 104) << 2)) & 0x0fffffffu;
            counter = (uint16_t)(counter + 1u);
            offset = sync_offset(clock, reference, correction);
        } while (offset <= min_offset);

        sync.event_counter = counter;
        sync.clock = clock;
    }

    uint16_t encoded_offset = 0;
    uint8_t unit_bit = 0;

    if (offset <= 0x257ed4) {
        if (offset >= 0x3bfc4) {
            encoded_offset = (uint16_t)(offset / 300);
            unit_bit = 0x20;
        } else {
            encoded_offset = (uint16_t)(offset / 30);
        }
    }

    uint8_t offset_lo = (uint8_t)encoded_offset;
    uint8_t offset_hi = (uint8_t)(((encoded_offset >> 8) & 31u) | unit_bit);

    uint8_t map_hi = sync.channel_map[4];
    uint16_t sca = load_u16((uintptr_t)p_lld_env + 214);
    unsigned descriptor_index = load_u8(env + 135) * 9u;
    sync.channel_map[4] = (uint8_t)((map_hi & 31u) | ((unsigned)sca << 5));

    uint16_t event_counter = sync.event_counter;
    uintptr_t em_base = (uintptr_t)em_map(0x1400);
    unsigned descriptor = (uint8_t)(descriptor_index + 1u) * 14u;
    uint16_t packet = load_u16(em_base + descriptor + 12u);

    if (!packet)
        adv_assert(1290);

    uint16_t properties = load_u16(env + 116);
    unsigned field_offset = (properties & 32u) ? 0u : 6u;
    if (properties & 4u)
        field_offset += 6u;

    em_base = (uintptr_t)em_map(0x1400);
    uint16_t header = load_u16(em_base + descriptor + 6u);
    field_offset += (header & 0x1000u) ? 5u : 2u;

    uint16_t field = (uint16_t)(packet + (uint8_t)field_offset);
    *em_map(field) = offset_lo;
    *em_map((uint16_t)(field + 1u)) = offset_hi;
    *em_map((uint16_t)(field + 16u)) = (uint8_t)event_counter;
    *em_map((uint16_t)(field + 17u)) = (uint8_t)(event_counter >> 8);

    void *map_dst = (void *)em_map((uint16_t)(field + 4u));
    return (uint32_t)(uintptr_t)sync_info_memcpy(map_dst, sync.channel_map, 5);
}
