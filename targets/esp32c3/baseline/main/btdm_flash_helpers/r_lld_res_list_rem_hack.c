/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Bind .LANCHOR0 and .LANCHOR3 to the original lld.o storage, not to
 * replacement arrays. If these labels or lld_wl_search are local, expose
 * them when linking this translation unit with the original object.
 *
 * The search arguments are represented as raw RV32 argument words so
 * both are forwarded unchanged.
 */
extern unsigned char ral_records[10][13] __asm__("w59_lld_LANCHOR0");
extern unsigned char *volatile wl_saved_records[12] __asm__("w59_lld_LANCHOR3");

extern uint32_t r_lld_ral_search(uintptr_t arg0, uintptr_t arg1);
extern uint32_t lld_wl_search(uintptr_t arg0, uintptr_t arg1);
extern unsigned char *r_emi_get_mem_addr_by_offset(uint16_t offset);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

struct osi_funcs_layout {
    unsigned char reserved[116];
    unsigned char *(*allocate)(size_t size);
};

extern const struct osi_funcs_layout *r_osi_funcs_p;

_Static_assert(sizeof(void *) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct osi_funcs_layout, allocate) == 116,
               "incorrect allocator slot");

/* Use alternate C names to retain the external calls at fixed sizes. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");

static inline volatile uint16_t *ral_control(uint32_t stride)
{
    return (volatile uint16_t *)
        (r_emi_get_mem_addr_by_offset(0x0c60) + stride);
}

uint32_t r_lld_res_list_rem_hack(uintptr_t arg0, uintptr_t arg1)
{
    uint32_t index = r_lld_ral_search(arg0, arg1);
    if (index > 9u)
        return 2u;

    uint32_t stride = 52u * index;

    if ((*ral_control(stride) & 0x2000u) != 0 &&
        (*ral_control(stride) & 0x0002u) != 0) {
        uint32_t wl_index = lld_wl_search(arg0, arg1);
        if (wl_index <= 11u) {
            unsigned char *volatile *slot = &wl_saved_records[wl_index];

            if (*slot == NULL)
                *slot = r_osi_funcs_p->allocate(23);

            unsigned char *record = *slot;
            if (record != NULL) {
                record[0] = (unsigned char)(*ral_control(stride) & 1u);

                record = *slot;
                const unsigned char *source =
                    r_emi_get_mem_addr_by_offset((uint16_t)(0x0c78u + stride));
                call_memcpy(record + 1, source, 6);

                record = *slot;
                source =
                    r_emi_get_mem_addr_by_offset((uint16_t)(0x0c62u + stride));
                call_memcpy(record + 7, source, 16);
            }
        }
    }

    uint16_t control = *ral_control(stride);
    *ral_control(stride) = (uint16_t)(control & 0x7fffu);

    call_memset(ral_records[index], 0, 13);

    control = *ral_control(stride);
    r_ble_log_internal_x1(0x408800c9u, (index << 16) | control);
    return 0u;
}
