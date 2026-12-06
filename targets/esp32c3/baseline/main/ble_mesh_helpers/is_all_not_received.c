/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly identifies the format strings but does not include their
 * bytes. To preserve the logging calls exactly, supply these arrays at link
 * time with the NUL-terminated contents of .LC0, .LC5, and .LC6, respectively.
 */

uint32_t is_all_not_received(const uint8_t *bitmap, uint32_t bit_count)
{
    if (bitmap == 0 || bit_count == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return 1;
    }

    bt_mesh_lib_log_info("Check all not received, total 0x%08lx");

    for (uint32_t i = 0; i < bit_count; ++i) {
        uint32_t byte_index = i >> 3;
        uint32_t bit_index = i & 7u;

        bt_mesh_lib_log_info("Check received, number 0x%08lx, byte %lu, bit %d, %d",
                             i, byte_index, bit_index, 0);

        /* Read after the log call, including when revisiting the same byte. */
        uint32_t byte = ((const volatile uint8_t *)bitmap)[byte_index];
        if (((byte >> bit_index) & 1u) == 0)
            return 0;
    }

    return 1;
}
