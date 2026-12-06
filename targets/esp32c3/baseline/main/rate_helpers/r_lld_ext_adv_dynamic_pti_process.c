/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*pti_collect_fn)(void *, uint32_t, uint32_t, void *);
typedef uint32_t (*pti_finish_fn)(uint32_t, uint32_t, void *);
typedef void (*pti_assert_fn)(uint32_t, const char *, uint32_t);
typedef uintptr_t (*pti_map_fn)(uint32_t);

static void pti_assert(uint32_t line)
{
    ((pti_assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", line);
}

static void pti_update_register(volatile uint32_t *reg, uint32_t index,
                                uint32_t value, uint32_t clear_mask,
                                uint32_t invalid_mask, uint32_t index_line,
                                uint32_t value_line)
{
    if (index > 11)
        pti_assert(index_line);
    if (value & invalid_mask)
        pti_assert(value_line);

    uint32_t old = *reg;
    *reg = (old & ~clear_mask) | value;
}

typedef struct {
    volatile uint16_t *destination;
    uint16_t value;
} pti_desc_write;

static volatile uint16_t *pti_desc_addr(uint32_t offset)
{
    uintptr_t base = ((pti_map_fn)r_plf_funcs_p[188 / 4])(0x1400);
    return (volatile uint16_t *)(base + offset);
}

static pti_desc_write pti_prepare_desc_write(uint32_t offset, uint32_t value,
                                            uint32_t keep_mask)
{
    uint32_t old = *pti_desc_addr(offset);
    pti_desc_write write;
    write.value = (uint16_t)((old & keep_mask) | value);

    /* The original resolves the address separately for the read and write. */
    write.destination = pti_desc_addr(offset);
    return write;
}

static void pti_update_desc_priority(uint32_t offset, uint32_t value)
{
    value <<= 8;
    if (value & 0xf000u)
        pti_assert(831);

    pti_desc_write write = pti_prepare_desc_write(offset, value, 0xf0ffu);
    *write.destination = write.value;
}

static pti_desc_write pti_prepare_desc_flag(uint32_t offset, uint32_t value)
{
    value <<= 12;
    if (value & 0xfffff000u)
        if (value & 0xffffe000u)
            pti_assert(819);

    return pti_prepare_desc_write(offset, value, 0xefffu);
}

uint32_t r_lld_ext_adv_dynamic_pti_process(void *env, uint32_t arg1,
                                          uint32_t arg2)
{
    _Alignas(8) uint8_t pti[24];
    void *(*volatile zero_buffer)(void *, int, size_t) = memset;
    zero_buffer(pti, 0, sizeof pti);

    const uint8_t *bytes = env;
    uint32_t index = bytes[135];
    uint8_t first = (uint8_t)(9u * index);
    uint8_t second = (uint8_t)(first + 1u);
    uint32_t mode = bytes[116] & 3u;

    ((pti_collect_fn)r_ip_funcs_p[1884 / 4])(env, arg1, arg2, pti);

    volatile uint32_t *reg =
        (volatile uint32_t *)(uintptr_t)(0x6003132cu + 4u * index);

    pti_update_register(reg, index, pti[5], 0x0000000fu,
                        0x000000f0u, 0x29bbu, 0x29bdu);
    pti_update_register(reg, index, (uint32_t)pti[6] << 29, 0x20000000u,
                        0xc0000000u, 0x295au, 0x295cu);
    pti_update_register(reg, index, (uint32_t)pti[0] << 8, 0x00000f00u,
                        0x0000f000u, 0x299bu, 0x299du);
    pti_update_register(reg, index, (uint32_t)pti[1] << 30, 0x40000000u,
                        0x80000000u, 0x294au, 0x294cu);

    uint32_t first_offset = 14u * first + 10u;
    uint32_t second_offset = 14u * second + 10u;

    pti_update_desc_priority(first_offset, pti[3]);
    pti_desc_write write = pti_prepare_desc_flag(first_offset, pti[4]);
    *write.destination = write.value;

    pti_update_desc_priority(second_offset, pti[3]);
    write = pti_prepare_desc_flag(second_offset, pti[4]);
    pti_finish_fn finish = (pti_finish_fn)r_ip_funcs_p[1888 / 4];
    *write.destination = write.value;

    return finish(mode, second, pti);
}
