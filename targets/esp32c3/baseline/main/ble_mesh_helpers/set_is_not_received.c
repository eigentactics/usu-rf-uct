/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Supply these two NUL-terminated arrays at link time with the exact bytes
 * of .LC0 and .LC3 from mbt_util.c.o. The disassembly shows the relocations
 * but not the literal contents; substitute strings would change the log calls.
 */

extern void bt_mesh_lib_log_info(const char *format, ...);

/* The null path forwards the logger's a0 value unchanged on RV32. */
extern uintptr_t bt_mesh_lib_log_error(const char *format, ...);

uintptr_t set_is_not_received(uint8_t *bitmap, uint32_t index)
{
    if (bitmap == 0)
        return bt_mesh_lib_log_error("%s, Invalid parameter", "set_received");

    uint32_t byte_index = index >> 3;
    uint32_t bit_index = index & 7u;

    bt_mesh_lib_log_info("Set received, number 0x%08lx, byte %lu, bit %d, %d", index, byte_index,
                         bit_index, 0u);

    uint8_t *byte = bitmap + byte_index;
    *byte = (uint8_t)(*byte | (1u << bit_index));
    return (uintptr_t)byte;
}
