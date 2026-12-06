/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_info(const char *format, ...);
extern void bt_mesh_lib_log_error(const char *format, ...);

/*
 * The disassembly shows the relocations but not the referenced bytes.
 * To preserve the log calls exactly, supply these three arrays from
 * mbt_util.c.o under the external names below.
 */

void set_all_not_received(uint8_t *bitmap, uint32_t count)
{
    if (bitmap == 0 || count == 0) {
        bt_mesh_lib_log_error("%s, Invalid parameter", __func__);
        return;
    }

    bt_mesh_lib_log_info("Set all not received, total 0x%08lx");

    for (uint32_t i = 0; i < count; ++i) {
        uint32_t byte_index = i >> 3;
        uint32_t bit_index = i & 7u;

        bt_mesh_lib_log_info("Set received, number 0x%08lx, byte %lu, bit %d, %d",
                             i, byte_index, bit_index, 0);

        volatile uint8_t *byte = bitmap + byte_index;
        *byte = (uint8_t)(*byte | (1u << bit_index));
    }
}
