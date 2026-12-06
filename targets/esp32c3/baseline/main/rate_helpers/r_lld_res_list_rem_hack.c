/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;

extern uint8_t lld_rpa_res_list[130];
extern uint8_t *volatile lld_wl_res_list[12];
extern uint32_t lld_wl_search(uint32_t, uint32_t);

/* Keep these as external calls even when the lengths are constant. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern void *fill_bytes(void *, int, size_t) __asm__("memset");

typedef uint32_t (*res_search_fn)(uint32_t, uint32_t);
typedef uintptr_t (*map_fn)(uint32_t);
typedef uint8_t *(*alloc_fn)(size_t);

static uintptr_t map_offset(uint32_t offset)
{
    return ((map_fn)r_plf_funcs_p[47])(offset);
}

static volatile uint16_t *entry_control(uint32_t stride)
{
    return (volatile uint16_t *)(map_offset(0x0c60u) + stride);
}

uint32_t r_lld_res_list_rem_hack(uint32_t arg0, uint32_t arg1)
{
    uint32_t index = ((res_search_fn)r_ip_funcs_p[152])(arg0, arg1);
    if (index > 9u)
        return 2u;

    uint32_t stride = index * 52u;
    if ((*entry_control(stride) & 0x2000u) != 0u &&
        (*entry_control(stride) & 0x0002u) != 0u) {
        uint32_t wl_index = lld_wl_search(arg0, arg1);
        if (wl_index <= 11u) {
            uint8_t *volatile *slot = &lld_wl_res_list[wl_index];
            if (*slot == NULL)
                *slot = ((alloc_fn)r_osi_funcs_p[29])(23u);

            uint8_t *record = *slot;
            if (record != NULL) {
                *record = (uint8_t)(*entry_control(stride) & 1u);

                uint8_t *dst = *slot + 1;
                const void *src =
                    (const void *)map_offset((uint16_t)(0x0c78u + stride));
                copy_bytes(dst, src, 6u);

                record = *slot;
                src = (const void *)map_offset((uint16_t)(0x0c62u + stride));
                copy_bytes(record + 7, src, 16u);
            }
        }
    }

    uint16_t control = *entry_control(stride);
    volatile uint16_t *target = entry_control(stride);
    *target = (uint16_t)(control & 0x7fffu);

    fill_bytes(lld_rpa_res_list + index * 13u, 0, 13u);
    return 0u;
}
