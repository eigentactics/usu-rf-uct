/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*pti_enabled_fn)(void *);
typedef void (*pti_get_fn)(void *, void *);
typedef void (*pti_assert_fn)(uint32_t, const char *, uint32_t);
typedef uintptr_t (*pti_em_base_fn)(uint32_t);

static void pti_assert(uint32_t line)
{
    ((pti_assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_per_adv.c", line);
}

static uintptr_t pti_em_base(void)
{
    return ((pti_em_base_fn)r_plf_funcs_p[188 / 4])(0x1400u);
}

static void pti_update_ctl(volatile uint32_t *reg, uint32_t keep,
                           uint32_t field)
{
    uint32_t old = *reg;
    *reg = (old & keep) | field;
}

static void pti_update_desc(uint32_t offset, uint32_t keep, uint32_t field)
{
    uintptr_t base = pti_em_base();
    uint16_t old = *(volatile uint16_t *)(base + offset);
    uint16_t value = (uint16_t)((old & keep) | field);

    base = pti_em_base();
    *(volatile uint16_t *)(base + offset) = value;
}

uint32_t r_lld_per_adv_dynamic_pti_process(void *event)
{
    uint32_t storage[5] = {0};
    const unsigned char *pti = (const unsigned char *)storage;
    uint32_t activity, field, offset;
    uint8_t index;
    volatile uint32_t *ctl;

    if (event == 0)
        return 0;
    if (!((pti_enabled_fn)r_modules_funcs_p[408 / 4])(event))
        return 0;

    ((pti_get_fn)r_ip_funcs_p[1940 / 4])(event, storage);
    activity = ((const unsigned char *)event)[82];
    index = (uint8_t)(activity * 9u);
    ctl = (volatile uint32_t *)(uintptr_t)(0x6003132cu + 4u * activity);

    field = pti[7];
    if (activity > 11u)
        pti_assert(0x29bbu);
    if (field & 0xf0u)
        pti_assert(0x29bdu);
    pti_update_ctl(ctl, 0xfffffff0u, field);

    field = pti[8];
    if (activity > 11u)
        pti_assert(0x295au);
    field <<= 29;
    if (field & 0xc0000000u)
        pti_assert(0x295cu);
    pti_update_ctl(ctl, 0xdfffffffu, field);

    field = pti[0];
    if (activity > 11u)
        pti_assert(0x299bu);
    field <<= 8;
    if (field & 0xf000u)
        pti_assert(0x299du);
    pti_update_ctl(ctl, 0xfffff0ffu, field);

    field = pti[1];
    if (activity > 11u)
        pti_assert(0x294au);
    field <<= 30;
    if (field & 0x80000000u)
        pti_assert(0x294cu);
    pti_update_ctl(ctl, 0xbfffffffu, field);

    offset = 14u * index + 10u;
    field = (uint32_t)pti[3] << 8;
    if (field & 0xfffff0ffu)
        pti_assert(831u);
    pti_update_desc(offset, 0xfffff0ffu, field);

    field = (uint32_t)pti[4] << 12;
    if (field & 0xffffefffu)
        pti_assert(819u);
    pti_update_desc(offset, 0xffffefffu, field);

    for (;;) {
        uint32_t row;
        uintptr_t base, link_addr;
        uint16_t old, value;
        pti_em_base_fn resolve_link;

        field = (uint32_t)pti[5] << 8;
        index = (uint8_t)(index + 1u);
        if (field & 0xfffff0ffu)
            pti_assert(831u);
        row = 14u * index;
        offset = row + 10u;
        pti_update_desc(offset, 0xfffff0ffu, field);

        field = (uint32_t)pti[6] << 12;
        if (field & 0xffffefffu)
            pti_assert(819u);
        base = pti_em_base();
        old = *(volatile uint16_t *)(base + offset);
        value = (uint16_t)((old & 0xffffefffu) | field);
        base = pti_em_base();
        resolve_link = (pti_em_base_fn)r_plf_funcs_p[188 / 4];
        *(volatile uint16_t *)(base + offset) = value;

        link_addr = resolve_link(0x1400u) + row;
        if ((*(volatile uint16_t *)link_addr & 0x7fffu) == 0)
            return (uint32_t)link_addr;
    }
}
