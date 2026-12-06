/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern int32_t r_emi_get_em_mapping_idx_by_offset(uint32_t offset);
/* Preserve the raw RV32 a0 value left by the last call. */
extern uint32_t r_ble_log_internal_x3(uint32_t tag, uint32_t offset,
                                     uint32_t mapping, uint32_t state);
extern void r_assert_err(const char *condition, const char *file, int line);
/* "emi.c", .LC0 of emi.o, exported by the archive rewrite. */
extern const char emi_file[] __asm__("w59_emi_LC0");

typedef uint32_t (*emi_release_fn)(void *);

struct emi_osi_table {
    uint32_t reserved[31];
    emi_release_fn release;
};

extern const volatile struct emi_osi_table *volatile r_osi_funcs_p;

_Static_assert(offsetof(struct emi_osi_table, release) == 124,
               "Unexpected OSI table layout");

/* EM mapping registers: entries 0..47 and 48..55 live in two banks. */
#define EMI_MAPPING_LOW   UINT32_C(0x60031204)
#define EMI_MAPPING_HIGH  UINT32_C(0x60031220)
#define EMI_ENABLE_0      UINT32_C(0x600312c4) /* entries 0..31 */
#define EMI_ENABLE_1      UINT32_C(0x600312c8) /* entries 32..47 */
#define EMI_ENABLE_2      UINT32_C(0x60031300) /* entries 48..55 */
#define EMI_MAPPING_ADDR  UINT32_C(0x0003ffff)
#define EMI_MAPPING_MAX   55

/* Retail repeats the range assertion before every register access. */
static void check_idx(int32_t idx, int line)
{
    if ((uint32_t)idx > EMI_MAPPING_MAX)
        r_assert_err(0, emi_file, line);
}

static volatile uint32_t *enable_reg(int32_t idx, uint32_t *bit)
{
    if (idx <= 31) {
        *bit = (uint32_t)idx;
        return (volatile uint32_t *)(uintptr_t)EMI_ENABLE_0;
    }
    if (idx <= 47) {
        *bit = (uint32_t)idx - 32u;
        return (volatile uint32_t *)(uintptr_t)EMI_ENABLE_1;
    }
    *bit = (uint32_t)idx - 48u;
    return (volatile uint32_t *)(uintptr_t)EMI_ENABLE_2;
}

uint32_t emi_reset_em_mapping_by_offset(uint32_t offset)
{
    int32_t idx = r_emi_get_em_mapping_idx_by_offset(offset);
    uint32_t bit;

    check_idx(idx, 10184);

    uintptr_t mapping_base = idx <= 47 ? EMI_MAPPING_LOW : EMI_MAPPING_HIGH;
    volatile uint32_t *mapping =
        (volatile uint32_t *)(mapping_base + 4u * (uint32_t)idx);
    uint32_t logged_mapping = *mapping & EMI_MAPPING_ADDR;

    volatile uint32_t *enable = enable_reg(idx, &bit);
    uint32_t logged_enabled = (*enable & (UINT32_C(1) << bit)) >> bit;
    uint32_t result = r_ble_log_internal_x3(
        0x20680259u, offset, logged_mapping,
        (uint32_t)idx | ((logged_enabled << 16) & 0x00ff0000u));

    enable = enable_reg(idx, &bit);
    if ((uint8_t)((*enable & (UINT32_C(1) << bit)) >> bit) != 0u) {
        check_idx(idx, 10234);
        enable = enable_reg(idx, &bit);
        *enable = *enable & ~(UINT32_C(1) << bit);
    }

    check_idx(idx, 10184);
    if ((*mapping & EMI_MAPPING_ADDR) != 0u) {
        check_idx(idx, 10184);
        uintptr_t address = 0x3fc00000u | ((*mapping << 2) & 0x000ffffcu);
        result = r_osi_funcs_p->release((void *)address);
        check_idx(idx, 10177);
        *mapping = *mapping & ~EMI_MAPPING_ADDR;
    }
    return result;
}
