/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The disassembly does not include the bytes at .LANCHOR7 or .LC0.
 * The link must expose both labels from the pinned lld.o (or supply
 * byte-identical definitions) when replacing r_lld_res_list_add.
 */
extern const unsigned char ral_reference[16] __asm__("w59_lld_LANCHOR7");
extern const char ral_assert_context[] __asm__("w59_lld_LC0");
extern volatile uint8_t privacy_en;

/* Use distinct C names so the library calls are not expanded as builtins. */
extern void *ral_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int ral_memcmp(const void *, const void *, size_t) __asm__("memcmp");

extern uint32_t r_lld_ral_search(const void *address, uint32_t address_type);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint16_t offset);
extern void r_assert_err(uint32_t condition, const char *context, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

typedef uint16_t ral_halfword __attribute__((__may_alias__));

uint32_t r_lld_res_list_add(const void *address, const void *key_at_2,
                           const void *key_at_30, uint32_t address_type,
                           uint32_t bit14_arg, uint32_t bit13_arg)
{
    enum { RAL_BASE = 0x0c60, RAL_STRIDE = 52, RAL_COUNT = 10 };
    _Alignas(16) unsigned char reference[16];

    ral_memcpy(reference, ral_reference, sizeof reference);
    int cmp30 = ral_memcmp(key_at_30, reference, sizeof reference);
    int cmp2 = ral_memcmp(key_at_2, reference, sizeof reference);

    if (r_lld_ral_search(address, address_type) < RAL_COUNT)
        return 18;

    uint32_t slot;
    uint32_t displacement;
    for (slot = 0; slot < RAL_COUNT; ++slot) {
        uintptr_t base = r_emi_get_mem_addr_by_offset(RAL_BASE);
        displacement = slot * RAL_STRIDE;
        if ((*(volatile ral_halfword *)(base + displacement) & 0x8000u) == 0)
            break;
    }
    if (slot == RAL_COUNT)
        return 7;

    void *dest = (void *)r_emi_get_mem_addr_by_offset(
        (uint16_t)(RAL_BASE + displacement + 24u));
    ral_memcpy(dest, address, 6);

    if (cmp30 != 0) {
        dest = (void *)r_emi_get_mem_addr_by_offset(
            (uint16_t)(RAL_BASE + displacement + 30u));
        ral_memcpy(dest, key_at_30, 16);
    }
    if (cmp2 != 0) {
        dest = (void *)r_emi_get_mem_addr_by_offset(
            (uint16_t)(RAL_BASE + displacement + 2u));
        ral_memcpy(dest, key_at_2, 16);
    }

    uint32_t privacy = privacy_en;
    uint16_t control = (uint16_t)(0x8000u | address_type
        | (privacy << 11)
        | (bit13_arg << 13)
        | (bit14_arg << 14)
        | (cmp30 != 0 ? 0x0060u : 0u)
        | (cmp2 != 0 ? 0x0006u : 0u));

    if ((address_type & ~UINT32_C(1)) != 0)
        r_assert_err(0, ral_assert_context, 102);

    uintptr_t base = r_emi_get_mem_addr_by_offset(RAL_BASE);
    *(volatile ral_halfword *)(base + displacement) = control;

    base = r_emi_get_mem_addr_by_offset(RAL_BASE);
    uint32_t readback = *(volatile ral_halfword *)(base + displacement);
    r_ble_log_internal_x1(UINT32_C(0x408800d5), (slot << 16) | readback);
    return 0;
}
