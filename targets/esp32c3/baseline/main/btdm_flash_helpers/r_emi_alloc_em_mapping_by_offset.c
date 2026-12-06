/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int32_t r_emi_get_em_mapping_idx_by_offset(uint32_t offset);
extern int32_t g_bt_plf_log_level;
extern int ets_printf(const char *format, ...);
extern void r_assert_param(uint32_t param0, uint32_t param1,
                           const char *file, int32_t line);
extern void r_assert_err(const char *condition, const char *file, int32_t line);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t arg1,
                                 uint32_t arg2, int32_t arg3);

typedef void *(*emi_alloc_fn)(size_t);
extern const unsigned char *r_osi_funcs_p;

/*
 * The disassembly gives the literal labels but not their contents.
 * For exact diagnostic behavior, provide these three symbols at link time
 * with the original NUL-terminated bytes of .LC0, .LC16, and .LC17 from emi.o.
 */
extern const char emi_alloc_lc0[] __asm__("w59_emi_LC0");
extern const char emi_alloc_lc16[] __asm__("w59_emi_LC16");
extern const char emi_alloc_lc17[] __asm__("w59_emi_LC17");

static volatile uint32_t *emi_mmio(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

uint32_t r_emi_alloc_em_mapping_by_offset(uint32_t offset, uint32_t size)
{
    const int32_t idx = r_emi_get_em_mapping_idx_by_offset(offset);
    const uint32_t uidx = (uint32_t)idx;
    const uint32_t field_mask = UINT32_C(0x0003ffff);
    volatile uint32_t *enable;
    uint32_t bit_index;

    if (idx <= 31) {
        enable = emi_mmio(UINT32_C(0x600312c4));
        bit_index = uidx;
    } else if (idx <= 47) {
        enable = emi_mmio(UINT32_C(0x600312c8));
        bit_index = uidx - 32u;
    } else {
        enable = emi_mmio(UINT32_C(0x60031300));
        bit_index = uidx - 48u;
    }

    /* RV32 register shifts use only the low five bits of the count. */
    const uint32_t bit = UINT32_C(1) << (bit_index & 31u);

    if ((*enable & bit) != 0u) {
        if (g_bt_plf_log_level > 0)
            ets_printf(emi_alloc_lc16, idx);
        r_assert_param(offset, 0u, emi_alloc_lc0, 377);
        return 31u;
    }

    if (uidx > 55u)
        r_assert_err(NULL, emi_alloc_lc0, 0x27c8);

    const uint32_t base = idx <= 47 ? UINT32_C(0x60031204)
                                    : UINT32_C(0x60031220);
    volatile uint32_t *const mapping = emi_mmio(base + 4u * uidx);

    if ((*mapping & field_mask) != 0u) {
        if (g_bt_plf_log_level > 0)
            ets_printf(emi_alloc_lc17, idx);
        r_assert_param(offset, 0u, emi_alloc_lc0, 383);
        return 31u;
    }

    const emi_alloc_fn allocate =
        *(const emi_alloc_fn *)(const void *)(r_osi_funcs_p + 120u);
    void *const allocation = allocate((size_t)size);
    if (allocation == NULL)
        return 7u;

    const uint32_t field = ((uint32_t)(uintptr_t)allocation >> 2) & field_mask;

    if (uidx > 55u)
        r_assert_err(NULL, emi_alloc_lc0, 0x27c1);

    *mapping = (*mapping & ~field_mask) | field;

    if (uidx > 55u)
        r_assert_err(NULL, emi_alloc_lc0, 0x27fa);

    *enable = *enable | bit;

    const uint32_t mapping_value = *mapping;
    r_ble_log_internal_x3(UINT32_C(0x20680257), size, mapping_value, idx);
    return 0u;
}
