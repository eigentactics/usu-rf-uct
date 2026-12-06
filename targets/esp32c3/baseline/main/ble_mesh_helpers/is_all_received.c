/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * Define these arrays with the exact NUL-terminated bytes of .LC0, .LC5,
 * and .LC7 from mbt_util.c.o. The disassembly gives the relocations but
 * not the string contents, and the original .LC labels are local.
 */

bool is_all_received(const uint8_t *bitmap, uint32_t bit_count)
{
    if (bitmap == 0 || bit_count == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return true;
    }

    bt_mesh_lib_log_info("Check all received, total 0x%08lx");

    for (uint32_t i = 0; i < bit_count; ++i) {
        uint32_t byte_index = i >> 3;
        uint32_t bit_index = i & 7u;

        bt_mesh_lib_log_info("Check received, number 0x%08lx, byte %lu, bit %d, %d", i, byte_index, bit_index, 1);

        if ((bitmap[byte_index] >> bit_index) & 1u)
            return false;
    }

    return true;
}
