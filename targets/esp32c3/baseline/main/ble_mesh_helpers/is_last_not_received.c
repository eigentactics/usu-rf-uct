/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t bitmap_floatunsisf(uint32_t) __asm__("__floatunsisf");
extern uint32_t bitmap_mulsf3(uint32_t, uint32_t) __asm__("__mulsf3");
extern uint32_t bitmap_ceil(uint32_t) __asm__("bt_mesh_ext_ceil");
extern uint32_t bitmap_popcount(uint32_t) __asm__("__popcountsi2");
extern uint32_t bitmap_ffs(uint32_t) __asm__("__ffssi2");

extern void bt_mesh_lib_log_error(const char *, ...);
extern void bt_mesh_lib_log_info(const char *, ...);

int is_last_not_received(const void *bitmap, uint32_t total,
                         uint32_t last_index)
{
    if (bitmap == 0 || last_index >= total) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return 0;
    }

    /* RV32 soft-float passes binary32 values as raw register bits. */
    uint32_t total_bits = bitmap_floatunsisf(total);
    uint32_t scaled_bits = bitmap_mulsf3(total_bits, UINT32_C(0x3e000000));
    uint32_t byte_count = bitmap_ceil(scaled_bits);
    uint32_t remainder = total & 7u;
    uint32_t tail_mask = (1u << remainder) - 1u;
    uint32_t count = 0;
    uint32_t first = UINT32_MAX;
    uint32_t bit_base = UINT32_MAX;

    for (uint32_t i = 0; i != byte_count; ++i, bit_base += 8u) {
        uintptr_t address = (uintptr_t)bitmap + i;
        uint32_t byte = *(const volatile unsigned char *)address;

        if (remainder != 0 && i == byte_count - 1u)
            byte &= tail_mask;

        count += bitmap_popcount(byte);
        if (first == UINT32_MAX && count != 0)
            first = bit_base + bitmap_ffs(byte);
    }

    int result = count == 1u && first == last_index;
    bt_mesh_lib_log_info("Total 0x%04lx, number 0x%04lx, count %lu, offset %lu", total, last_index, count, first);
    return result;
}
