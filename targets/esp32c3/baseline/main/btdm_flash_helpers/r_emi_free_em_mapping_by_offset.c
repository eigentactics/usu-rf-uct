/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int32_t r_emi_get_em_mapping_idx_by_offset(uint32_t offset);
extern int32_t g_bt_plf_log_level;
extern int ets_printf(const char *format, ...);
extern void r_assert_err(int condition, const char *file, int line);
extern uint32_t r_ble_log_internal_x3(uint32_t event, uint32_t offset,
                                      uint32_t entry, int32_t index);

/*
 * The listing identifies these literals but does not contain their bytes.
 * The link must expose the original literals under these names (for example,
 * by exporting aliases before discarding emi.o's local symbols).
 */
extern const char emi_assert_file[] __asm__("w59_emi_LC0");
extern const char emi_inactive_format[] __asm__("w59_emi_LC18");
extern const char emi_empty_format[] __asm__("w59_emi_LC19");

struct emi_osi_table {
    uint32_t reserved[31];
    void (*free_block)(void *);
};

extern const struct emi_osi_table *r_osi_funcs_p;

uint32_t r_emi_free_em_mapping_by_offset(uint32_t offset)
{
    const int32_t index = r_emi_get_em_mapping_idx_by_offset(offset);
    const uint32_t i = (uint32_t)index;
    uintptr_t bitmap_addr;
    uint32_t bit;

    if (index <= 31) {
        bitmap_addr = 0x600312c4u;
        bit = i;
    } else if (index <= 47) {
        bitmap_addr = 0x600312c8u;
        bit = i - 32u;
    } else {
        bitmap_addr = 0x60031300u;
        bit = i - 48u;
    }

    volatile uint32_t *const bitmap = (volatile uint32_t *)bitmap_addr;
    const uint32_t mask = UINT32_C(1) << (bit & 31u);

    if ((*bitmap & mask) == 0u && g_bt_plf_log_level > 2)
        ets_printf(emi_inactive_format, index);

    if (i > 55u)
        r_assert_err(0, emi_assert_file, 0x27c8);

    const uintptr_t entry_base =
        index <= 47 ? 0x60031204u : 0x60031220u;
    volatile uint32_t *const entry =
        (volatile uint32_t *)(entry_base + (uintptr_t)i * 4u);

    if ((*entry & UINT32_C(0x0003ffff)) == 0u && g_bt_plf_log_level > 2)
        ets_printf(emi_empty_format, index);

    if (i > 55u)
        r_assert_err(0, emi_assert_file, 0x27fa);

    *bitmap = *bitmap & ~mask;

    if (i > 55u)
        r_assert_err(0, emi_assert_file, 0x27c8);

    const uint32_t word = *entry;
    const uintptr_t block =
        UINT32_C(0x3fc00000) | ((word << 2) & UINT32_C(0x000ffffc));
    r_osi_funcs_p->free_block((void *)block);

    if (i > 55u)
        r_assert_err(0, emi_assert_file, 0x27c1);

    *entry = *entry & UINT32_C(0xfffc0000);
    const uint32_t updated_entry = *entry;

    /* The original tail call forwards the logger's a0 unchanged. */
    return r_ble_log_internal_x3(UINT32_C(0x20680258), offset,
                                 updated_entry, index);
}
