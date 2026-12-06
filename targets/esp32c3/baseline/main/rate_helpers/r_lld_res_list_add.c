/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t privacy_en[];

typedef uint32_t (*res_list_lookup_fn)(uint32_t, uint32_t);
typedef uint8_t *(*exchange_mem_addr_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static uint8_t *exchange_mem_addr(uint32_t offset)
{
    return ((exchange_mem_addr_fn)r_plf_funcs_p[188 / 4])(offset);
}

uint32_t r_lld_res_list_add(uint32_t address, uint32_t irk_at_2,
                           uint32_t irk_at_30, uint32_t address_type,
                           uint32_t flag14, uint32_t flag13)
{
    static const uint8_t zero_irk[16] = {0};
    uint8_t reference_irk[16];
    const void *const addr = (const void *)(uintptr_t)address;
    const void *const irk2 = (const void *)(uintptr_t)irk_at_2;
    const void *const irk30 = (const void *)(uintptr_t)irk_at_30;
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    int (*volatile compare_bytes)(const void *, const void *, size_t) = memcmp;
    uint32_t slot;
    uint32_t offset;

    copy_bytes(reference_irk, zero_irk, sizeof reference_irk);
    const int has_irk30 = compare_bytes(irk30, reference_irk, 16) != 0;
    const int has_irk2 = compare_bytes(irk2, reference_irk, 16) != 0;

    if (((res_list_lookup_fn)r_ip_funcs_p[608 / 4])(address, address_type) < 10u)
        return 18u;

    for (slot = 0; slot < 10u; ++slot) {
        offset = slot * 52u;
        uint8_t *entry = exchange_mem_addr(0x0c60u) + offset;
        if ((*(volatile uint16_t *)entry & 0x8000u) == 0u)
            break;
    }
    if (slot == 10u)
        return 7u;

    copy_bytes(exchange_mem_addr((uint16_t)(0x0c78u + offset)), addr, 6);
    if (has_irk30)
        copy_bytes(exchange_mem_addr((uint16_t)(0x0c7eu + offset)), irk30, 16);
    if (has_irk2)
        copy_bytes(exchange_mem_addr((uint16_t)(0x0c62u + offset)), irk2, 16);

    const uint32_t privacy = privacy_en[0];
    const uint16_t control = (uint16_t)(
        0x8000u | (flag14 << 14) | (flag13 << 13) | (privacy << 11) |
        ((uint32_t)has_irk30 << 6) | ((uint32_t)has_irk30 << 5) |
        ((uint32_t)has_irk2 << 2) | ((uint32_t)has_irk2 << 1) |
        address_type);

    if ((address_type & ~UINT32_C(1)) != 0u)
        ((assert_fn)r_plf_funcs_p[8 / 4])(0u, "lld.c", 102u);

    uint8_t *entry = exchange_mem_addr(0x0c60u) + offset;
    *(volatile uint16_t *)entry = control;
    return 0u;
}
