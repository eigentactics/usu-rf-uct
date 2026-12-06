/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef void (*pti_get_fn)(void *, uint8_t *);
typedef uintptr_t (*em_map_fn)(uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

static uint32_t pti_assert(uint32_t line)
{
    return ((assert_fn)r_plf_funcs_p[8u / 4u])(0, "lld_adv.c", line);
}

static em_map_fn pti_em_mapper(void)
{
    return (em_map_fn)r_plf_funcs_p[188u / 4u];
}

struct pti_halfword_write {
    uintptr_t address;
    uint16_t value;
};

static struct pti_halfword_write
pti_prepare_halfword(uint32_t offset, uint32_t bits, uint32_t mask,
                     uint32_t line)
{
    struct pti_halfword_write write;

    if ((bits & ~mask) != 0)
        (void)pti_assert(line);

    uintptr_t address = pti_em_mapper()(0x1400u) + offset;
    uint16_t old = *(volatile uint16_t *)address;
    write.value = (uint16_t)(((uint32_t)old & ~mask) | bits);
    write.address = pti_em_mapper()(0x1400u) + offset;
    return write;
}

uint32_t r_lld_legacy_adv_dynamic_pti_process(void *env)
{
    _Alignas(16) uint8_t pti[14] = {0};
    uint32_t index = ((const uint8_t *)env)[135];
    uint32_t descriptor_offset = (uint32_t)(uint8_t)(index * 9u) * 14u;
    uint32_t field_offset = descriptor_offset + 10u;

    ((pti_get_fn)r_ip_funcs_p[1876u / 4u])(env, pti);

    struct pti_halfword_write write =
        pti_prepare_halfword(field_offset, (uint32_t)pti[0] << 8,
                             0x0f00u, 831u);
    *(volatile uint16_t *)write.address = write.value;

    write = pti_prepare_halfword(field_offset, (uint32_t)pti[1] << 12,
                                 0x1000u, 819u);
    em_map_fn map_next = pti_em_mapper();
    *(volatile uint16_t *)write.address = write.value;

    uintptr_t address = map_next(0x1400u) + descriptor_offset;
    uint32_t result = (uint32_t)address;
    if ((*(volatile uint16_t *)address & 0x7fffu) != 0) {
        address = pti_em_mapper()(0x1400u) + descriptor_offset;
        uint32_t link = *(volatile uint16_t *)address & 0x7fffu;
        uint32_t aux_field_offset = ((link - 0x1401u) / 14u) * 14u + 10u;

        write = pti_prepare_halfword(aux_field_offset, (uint32_t)pti[0] << 8,
                                     0x0f00u, 831u);
        *(volatile uint16_t *)write.address = write.value;

        write = pti_prepare_halfword(aux_field_offset, (uint32_t)pti[1] << 12,
                                     0x1000u, 819u);
        *(volatile uint16_t *)write.address = write.value;
        result = (uint32_t)write.address;
    }

    static const struct {
        uint32_t mask;
        uint32_t shift;
        uint32_t index_line;
        uint32_t value_line;
    } fields[] = {
        {0x0000000fu,  0u, 0x29bbu, 0x29bdu},
        {0x20000000u, 29u, 0x295au, 0x295cu},
        {0x00000f00u,  8u, 0x299bu, 0x299du},
        {0x40000000u, 30u, 0x294au, 0x294cu}
    };

    volatile uint32_t *reg =
        (volatile uint32_t *)(uintptr_t)(0x6003132cu + index * 4u);

    for (unsigned i = 0; i < 4u; ++i) {
        uint32_t value = pti[i + 2u];
        if (index > 11u)
            result = pti_assert(fields[i].index_line);

        uint32_t bits = value << fields[i].shift;
        uint32_t mask = fields[i].mask;
        if ((bits & ~mask) != 0)
            result = pti_assert(fields[i].value_line);

        *reg = (*reg & ~mask) | bits;
    }

    return result;
}
